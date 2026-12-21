"""Chrome + Playwright integration test on an ephemeral ORQEN server. No model calls.
Run with python -B ui_e2e.py [swarm-root]. Set SWARM_QA_SHOTS=1 to save screenshots alongside this file.
"""
import subprocess
from unittest.mock import patch
import os,sys,threading,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from fixtures.project_factory import project,git
from fixtures.review import response as review_response
sys.stdout.reconfigure(encoding='utf-8')
temp=tempfile.TemporaryDirectory(prefix='swarm-qa-')
home=Path(temp.name)
shots=Path(__file__).resolve().parent/'ui-screenshots'
if os.getenv('SWARM_QA_SHOTS'): shots.mkdir(exist_ok=True)
work=project(home)
initial_head=git(work,'rev-parse','HEAD')
os.environ['CODEX_SWARM_HOME']=str(home/'board')
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import console,session,isolation
isolation.WORKTREES=home/'worktrees'
history_record=session.board.create('Completed session to remove',[('agent-1','Saved history fixture')],workspace=work)
history_path=session.board.directory(history_record['id'])
history_data=session.board.read(history_path)
history_data['console']=dict(workspace=str(work),parallel=1)
history_data['status']='done'
session.board.save(history_path,history_data)
history_worktree=home/'worktrees'/('session-'+history_record['id'])
history_worktree.mkdir(parents=True)
(history_worktree/'saved.py').write_text('preserved local worktree',encoding='utf-8')
history_branch='orqen-history-'+history_record['id']
git(work,'branch',history_branch)
job_gate=threading.Event()
partial=threading.Event()
plan_gate=threading.Event();plan_gate.set()
review_gate=threading.Event();review_gate.set()
review_verdict='accept'
scenario='normal'
def fake(job,relay):
    job.model='model-qa'
    job.effort='medium'
    job.activity='Đang đọc yêu cầu'
    if scenario=='partial' and job.mode=='work' and job.write:
        (job.workspace/'index.html').write_bytes('Bản dở\n'.encode())
        partial.set()
    gate={'work':job_gate,'plan':plan_gate,'review':review_gate}.get(job.mode)
    while gate and not gate.wait(.04):
        if job.stop.is_set(): return {}
        while not job.guidance.empty():
            seq,msg=job.guidance.get_nowait();job.acknowledged.add(seq)
    job.track('thread/tokenUsage/updated', {'tokenUsage':{'total':{'inputTokens':234,'outputTokens':120}}})
    if job.mode=='plan': return {'plan':[dict(title='Tạo khung ứng dụng',brief='Viết HTML và CSS trong thư mục riêng theo yêu cầu.',owner='agent-1',deps=[],criteria=['Tạo khung HTML và CSS theo yêu cầu']),dict(title='Xử lý trạng thái ứng dụng',brief='Viết JavaScript xử lý sự kiện thêm việc và lưu vào máy.',owner='agent-2',deps=[1],criteria=['Xử lý thêm việc và lưu trạng thái vào máy'])]}
    if job.mode=='review': return review_response(job, verdict=review_verdict, report='Kiểm tra kết quả mới nhất.')
    if job.mode=='chat': return {'reply':'Chọn một việc trong danh sách, sau đó nhấn hoàn thành.'}
    if scenario=='blocked': return {'status':'blocked','report':'Thiếu tiêu chí nghiệm thu.','files':[]}
    files=[]
    if job.write:
        if scenario=='conflict':
            name='pricing.py'
            (job.workspace/name).write_bytes(('# '+job.task+'\n').encode())
        else:
            name='index.html' if job.task=='T1' else 'app.js'
            (job.workspace/name).write_bytes('Mới\n'.encode())
        files.append(name)
    return {'status':'done','report':'Đã hoàn thành '+job.task+'.\n\nMở tệp index.html trong trình duyệt để xem kết quả.\nKiểm tra thành công với dữ liệu mẫu. <html>','files':files}
ctrl=session.Session(work,runner=fake)
ctrl.models={'model-qa':['low','medium']}
server=console.LocalServer(ctrl)
threading.Thread(target=server.serve_forever,daemon=True).start()
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':1280,'height':800},locale='vi-VN',accept_downloads=True)
    page.add_init_script("localStorage.setItem('swarm.language', 'vi')")
    page.on('pageerror',lambda err: errors.append(str(err)))
    page.on('console',lambda msg: print(msg.type,msg.text) if msg.type=='error' else None)
    page.set_default_timeout(30000)
    expect.set_options(timeout=30000)
    find=page.locator
    click=page.click
    btn=lambda name:page.get_by_role('button',name=name,exact=True)
    def shot(name,w=1280,h=800):
        page.set_viewport_size({'width':w,'height':h})
        if os.getenv('SWARM_QA_SHOTS'): page.screenshot(path=shots/(name+'.png'),full_page=True)
        print(name, page.evaluate('''() => [document.documentElement.scrollWidth,document.documentElement.scrollHeight,document.getElementById('feed').clientHeight]'''))
        assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth')
        for area in ('dialog[open]','#tabs:visible','#detail:visible'):
            if find(area).count(): assert find(area).evaluate('el => el.scrollWidth <= el.clientWidth + 1'),(name,area)
        assert not errors,errors
    def sizes(name):
        if name in ('idle', 'working'):
            page.click('#language')
            expect(page.locator('html')).to_have_attribute('lang', 'en')
            page.wait_for_timeout(150)
            shots.mkdir(exist_ok=True)
            page.set_viewport_size({'width':1280,'height':800})
            original_path = page.locator('#path').text_content()
            page.locator('#path').evaluate("(node) => node.textContent = 'C:/Projects/demo-app'")
            page.screenshot(path=shots/('v3-start-en.png' if name == 'idle' else 'v3-running-en.png'),full_page=True)
            page.locator('#path').evaluate('(node, value) => node.textContent = value', original_path)
            page.click('#language')
            expect(page.locator('html')).to_have_attribute('lang', 'vi')
        for width in (360,768,1280): shot(f'{name}-{width}',width,800)
    def ok(): click('#dialog-actions [type=submit]');expect(find('#dialog')).not_to_be_visible()
    def send(txt):
        find('#message').fill(txt);page.keyboard.press('Control+Enter');expect(find('#message')).to_have_value('')
    def verify_and_apply(filename, diff):
        head=git(work,'rev-parse','HEAD')
        find('#merge-preview').press('Enter')
        expect(find('#dialog-body')).to_contain_text(filename)
        expect(find('pre.diff')).to_contain_text(diff)
        expect(find('#apply')).not_to_be_visible()
        sizes('combined' if diff.startswith('+') else 'revert')
        find('#verify').press('Enter');expect(find('#dialog-body')).to_contain_text('unittest');ok()
        assert git(work,'rev-parse','HEAD')==head
        click('#merge-preview');expect(find('pre.diff')).to_contain_text(diff)
        find('#apply').press('Enter');expect(find('#dialog-body')).to_contain_text(str(work))
        page.keyboard.press('Escape');expect(find('#dialog')).not_to_be_visible()
        assert git(work,'rev-parse','HEAD')==head
        click('#merge-preview');click('#apply');ok()
        assert git(work,'rev-parse','HEAD')!=head
    def cancel_session():
        btn('Hủy phiên').click();ok();expect(btn('Phiên mới')).to_be_visible()
        expect(find('#phase')).to_contain_text('Đã dừng')
        btn('Phiên mới').click();expect(find('#manual')).to_be_visible()
    try:
        payloads=[]
        page.on('request',lambda r: payloads.append(r.post_data_json) if r.method=='POST' else None)
        page.goto(server.url)
        expect(find('#goal')).to_be_visible()
        assert '#' not in page.url
        click('#history')
        expect(find('#dialog-title')).to_have_text('Lịch sử phiên')
        expect(find('#dialog-body')).to_contain_text(history_record['id'])
        btn('Xóa hồ sơ').click()
        expect(find('#dialog-title')).to_have_text('Xóa hồ sơ phiên?')
        expect(find('#dialog-body')).to_contain_text('nhánh Git vẫn còn trên máy')
        btn('Xóa hồ sơ').click()
        expect(find('#dialog-title')).to_have_text('Lịch sử phiên')
        expect(find('#dialog-body')).not_to_contain_text(history_record['id'])
        assert not history_path.exists()
        assert (history_worktree/'saved.py').read_text(encoding='utf-8')=='preserved local worktree'
        assert history_branch in git(work,'branch','--list',history_branch)
        assert not session.board.latest_path(work).exists()
        page.reload();expect(find('#goal')).to_be_visible()
        sizes('idle')
        page.click('#language')
        page.click('#help')
        expect(find('#dialog-title')).to_have_text('Getting started with ORQEN')
        expect(find('#dialog-body')).to_contain_text('Choose a project using the path')
        assert page.locator('dialog').evaluate("(node) => getComputedStyle(node).backgroundColor !== 'rgb(255, 255, 255)'")
        page.keyboard.press('Escape')
        page.click('#workspace')
        expect(find('#dialog-body')).to_contain_text('Absolute path on this computer')
        expect(find('#dialog-actions')).to_contain_text('Use this folder')
        page.keyboard.press('Escape')
        page.click('#language')
        find('#goal').fill('git status');click('#auto-run')
        expect(find('#dialog-body')).to_contain_text('## main')
        assert not ctrl.jobs and not ctrl.path
        page.keyboard.press('Escape');find('#goal').fill('')
        expect(find('#limits')).to_be_visible()
        find('#parallel').focus();page.keyboard.press('Tab');expect(find('#limits')).to_be_focused()
        page.keyboard.press('Enter')
        expect(find('#max-turns')).to_have_value('0')
        find('#max-turns').fill('12');find('#token-limit').fill('12000')
        expect(find('#effort-work')).to_be_disabled()
        find('#model-work').select_option('model-qa');find('#effort-work').select_option('medium')
        sizes('budget');ok()
        expect(find('#limits')).to_contain_text('12 lượt')
        click('[data-example="3"]');expect(find('#write-tip')).to_be_visible()
        expect(find('.draft-row')).to_have_count(2)
        expect(find('#turn-count')).to_contain_text('2 lượt')
        click('#auto-review');click('#repair');expect(find('#turn-count')).to_contain_text('tối đa 8');click('#auto-review')
        click('#plan');ok();expect(find('#draft')).to_be_visible()
        assert payloads[-1]['budget']['roles']['work']=={'model':'model-qa','effort':'medium'}
        click('#rows .draft-row:first-child summary');find('#rows .draft-row:first-child .deps input').check()
        assert find('#start').is_disabled();find('#rows .draft-row:first-child .deps input').uncheck()
        click('#write');expect(find('#write-tip')).not_to_be_visible()
        expect(find('#access-note')).to_contain_text('cô lập')
        click('#rows .draft-row:first-child .scope summary')
        find('.scope textarea').first.fill('../outside')
        expect(find('#start')).to_be_disabled()
        click('#write');expect(find('#start')).to_be_enabled()
        click('#write');expect(find('#start')).to_be_disabled()
        find('.scope textarea').first.fill('index.html');sizes('plan')
        click('#start');expect(find('#activity')).to_be_visible()
        assert payloads[-1]['mode']=='isolated' and payloads[-1]['plan'][0]['scope']==['index.html']
        assert payloads[-1]['budget']['tokenLimit']==12000
        running = dict(ctrl.jobs)
        assert running
        server.browser_enabled = True
        with patch.object(console.webbrowser, 'open', return_value=True) as opener:
            receipt = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(root/'scripts'/'console.py'),
                                      '--workspace', str(work), '--run', ctrl.path.name, '--launch'],
                                     capture_output=True, encoding='utf8', timeout=35)
            assert receipt.returncode == 0, receipt.stderr
            assert ctrl.path.name in receipt.stdout and server.token not in receipt.stdout
            opener.assert_called_once_with(server.url, new=2)
        assert ctrl.jobs == running and not list(ctrl.path.glob('open-*'))
        page.reload()
        expect(find('#activity')).to_be_visible()
        expect(find('#access')).to_contain_text('Cô lập')
        expect(find('#usage')).to_contain_text('/12')
        sizes('working');shot('worksmall',800,650)
        find('[data-tab="thread"]').press('ArrowRight')
        expect(find('[data-tab="graph"]')).to_be_focused()
        expect(find('#graph')).to_contain_text('Tạo khung ứng dụng')
        expect(find('#graph [data-task="T2"]')).to_contain_text('T1')
        sizes('graph')
        find('#graph [data-task="T2"] button').first.press('Enter')
        expect(find('#identity')).to_contain_text('T1')
        send('Ưu tiên bố cục trên điện thoại nhé.')
        find('#feed-filter').select_option('decisions');expect(find('#feed')).to_contain_text('Ưu tiên bố cục')
        find('#feed-filter').select_option('')
        click('.task[value="T2"]');send('Đảm bảo chạy ngoại tuyến.');click('.task[value="T1"]')
        btn('Tạm dừng').click();expect(btn('Tiếp tục')).to_be_visible();job_gate.set()
        expect(btn('Duyệt kết quả')).to_be_visible();sizes('review');shot('reviewsmall',800,650);shot('reviewdesk',1024,768)
        btn('Yêu cầu sửa').click();find('#dialog textarea').fill('Bổ sung kiểm tra.')
        ok();expect(find('#identity')).to_contain_text('Chờ chạy lại');btn('Tiếp tục').click();expect(btn('Duyệt kết quả')).to_be_visible()
        btn('Xem thay đổi').click();expect(find('pre')).to_contain_text('+Mới');click('#dismiss')
        btn('Duyệt kết quả').click();click('.task[value="T2"]');expect(btn('Duyệt kết quả')).to_be_visible();btn('Duyệt kết quả').click();expect(btn('Kết thúc phiên')).to_be_visible()
        assert all(p['commit'] for p in payloads if p['action'] in ('accept','changes'))
        assert git(work,'rev-parse','HEAD')==initial_head and not (work/'index.html').exists()
        send('Cách dùng ra sao?');expect(find('#feed')).to_contain_text('Chọn một việc trong danh sách')
        click('#usage');expect(find('#dialog-body')).to_contain_text('model-qa · medium');click('#dismiss')
        click('#access');expect(find('#max-turns')).to_have_value('12');find('#max-turns').fill('14')
        find('#dialog-body input').first.uncheck();ok();expect(find('#access')).to_contain_text('Chỉ đọc')
        click('#merge-preview');expect(find('pre.diff')).to_contain_text('+Mới')
        expect(find('#verify')).not_to_be_visible();page.keyboard.press('Escape')
        click('#access');find('#dialog-body input').first.check();ok();expect(find('#access')).to_contain_text('Cô lập')
        expect(find('#usage')).to_contain_text('/14');sizes('ready')
        for key in ['people','files','log']:
            click('[data-tab="'+key+'"]');sizes(key)
            if key=='people': expect(find('.person')).not_to_have_count(0);expect(find('#people')).to_contain_text('token')
        click('[data-tab="thread"]');page.set_viewport_size({'width':360,'height':800})
        btn('Kết thúc phiên').click();expect(find('#dialog-body')).to_contain_text('chưa áp dụng');page.keyboard.press('Escape')
        verify_and_apply('index.html','+Mới')
        assert (work/'index.html').is_file() and (work/'app.js').is_file()
        expect(find('#add-task')).not_to_be_visible();expect(btn('Yêu cầu sửa')).not_to_be_visible()
        click('#rollback');ok()
        assert (work/'index.html').is_file()
        verify_and_apply('index.html','-Mới')
        assert not git(work,'diff',initial_head,'HEAD')
        btn('Kết thúc phiên').click();ok();expect(btn('Phiên mới')).to_be_visible();sizes('closed')
        for caption,suffix in [('Tải bản phát lại','.html'),('Tải báo cáo','.md')]:
            with page.expect_download() as download: btn(caption).click()
            assert download.value.suggested_filename.endswith(suffix)
            assert 'Đã hoàn thành' in download.value.path().read_text(encoding='utf8') or suffix=='.html'
        btn('Dùng lại kế hoạch').click();expect(find('.draft-row')).to_have_count(2);assert not find('#write').is_checked()
        click('#discard');ok();find('#goal').fill('');expect(find('#recent')).to_be_visible();click('.history-item');expect(btn('Phiên mới')).to_be_visible();btn('Phiên mới').click();expect(find('#manual')).to_be_visible()
        scenario='conflict'
        old=git(work,'rev-parse','HEAD')
        click('[data-example="3"]');click('#write');click('#start')
        for key in ('T1','T2'):
            click('.task[value="'+key+'"]');btn('Duyệt kết quả').click()
            if key=='T1': expect(find('.task[value="T1"]')).to_contain_text('Đã ghép')
        expect(find('#run-note')).to_contain_text('pricing.py');sizes('conflict')
        assert git(work,'rev-parse','HEAD')==old
        expect(find('#apply')).not_to_be_visible();expect(btn('Yêu cầu sửa')).to_be_visible()
        cancel_session()
        scenario='partial';job_gate.clear()
        find('#goal').fill('Khôi phục công việc bị ngắt');click('#manual');click('#write');click('#start')
        expect(find('#activity')).to_be_visible();assert partial.wait(20)
        btn('Ngắt lượt').click();ok();expect(find('#recover')).to_be_visible()
        expect(find('#usage')).to_contain_text('chưa rõ số token')
        click('#recover');expect(find('#dialog-body')).to_contain_text('worktrees')
        find('#dialog-body textarea').fill('index.html');sizes('recover');ok()
        expect(btn('Duyệt kết quả')).to_be_visible();btn('Xem thay đổi').click()
        expect(find('pre.diff')).to_contain_text('+Bản dở');page.keyboard.press('Escape')
        assert git(work,'rev-parse','HEAD')==old and not (work/'index.html').exists()
        cancel_session()
        scenario='blocked';job_gate.set()
        find('#goal').fill('Đợi tiêu chí');click('#manual');click('#add-row')
        find('.draft-row').nth(1).locator('input').first.fill('Việc phụ thuộc')
        find('.draft-row').nth(1).locator('textarea').first.fill('Kiểm tra kết quả')
        find('.draft-row').nth(1).locator('select').select_option('agent-1')
        find('.draft-row').nth(1).locator('.deps summary').click()
        find('.draft-row').nth(1).locator('.deps input').check()
        click('#limits');find('#max-turns').fill('2');ok()
        click('#start');expect(find('#run-note')).to_contain_text('Thiếu tiêu chí')
        btn('Thử lại').click();click('#proposal');expect(find('#dialog-body')).to_contain_text('lượt')
        expect(btn('Duyệt điều chỉnh')).to_be_disabled()
        expect(find('#dialog-body')).to_contain_text('Không đủ lượt')
        sizes('proposal');btn('Từ chối').click();expect(find('#proposal')).not_to_be_visible()
        assert payloads[-1]['action']=='rejectReplan' and payloads[-1]['proposalId']
        cancel_session()
        find('#goal').fill('Xác minh trở ngại');click('#manual');click('#start')
        btn('Thử lại').click();click('#proposal');scenario='normal';ok()
        expect(find('.task[value="T2"]')).to_contain_text('Chờ duyệt')
        assert payloads[-1]['action']=='approveReplan' and payloads[-1]['proposalId']
        btn('Hủy phiên').click();ok();btn('Dùng lại kế hoạch').click()
        expect(find('.draft-row').nth(1)).to_contain_text('Chỉ đọc')
        click('#write');click('#start');expect(find('#run')).to_be_visible()
        assert payloads[-1]['plan'][1]['readOnly'] is True
        cancel_session()
        scenario='normal';job_gate.clear()
        find('#goal').fill('Đọc dự án');click('#manual');click('#add-row')
        find('.draft-row').nth(1).locator('input').first.fill('Việc thứ 2')
        find('.draft-row').nth(1).locator('textarea').first.fill('Đầu ra mẫu')
        click('#write');click('#auto-review');page.reload()
        expect(find('#draft')).to_be_visible();assert find('#auto-review').is_checked() and not find('#write').is_checked()
        expect(find('.draft-row').nth(1).locator('textarea').first).to_have_value('Đầu ra mẫu')
        click('#write');click('#workspace');find('#dialog-body input').fill(str(home));ok();expect(find('#goal')).to_have_value('');assert not find('#write').is_checked()
        find('#goal').fill('Phân tích dự án');plan_gate.clear();click('#plan');expect(find('#planning')).to_be_visible();click('#stop-plan');expect(find('#manual')).to_be_visible()
        click('#manual');click('#write');expect(find('#start')).to_be_disabled()
        expect(find('#direct')).to_be_visible();find('#direct').check();expect(find('#start')).to_be_enabled()
        click('#write');click('#auto-review');click('#start');expect(find('#activity')).to_be_visible()
        click('#add-task');find('#dialog-body input').first.fill('Đọc hướng dẫn');find('#dialog-body textarea').first.fill('Ghi lại cách khởi chạy.');ok();expect(find('#active-count')).to_contain_text('2/2')
        find('#feed-filter').select_option('group')
        ctrl._relay(ctrl.jobs['T1'],'agent-2','Nhớ kiểm tra yêu cầu trước khi chạy.');expect(find('#feed')).to_contain_text('Nhớ kiểm tra')
        sizes('group');find('#feed-filter').select_option('')
        click('.task[value="T1"]');expect(find('#feed')).to_contain_text('Nhớ kiểm tra')
        btn('Ngắt lượt').click();ok();expect(btn('Thử lại')).to_be_visible();btn('Thử lại').click();expect(find('#active-count')).to_contain_text('2/2')
        btn('Ngắt tất cả').click();ok();expect(find('#active-count')).to_contain_text('0/2');expect(find('#identity')).to_contain_text('Chờ chạy lại')
        review_verdict='blocked';job_gate.set();btn('Tiếp tục').click();expect(btn('Kiểm tra lại')).to_be_visible();sizes('blocked');shot('blockedphone',320,680)
        expect(find('.task[value="T2"]')).to_contain_text('Chờ duyệt')
        review_verdict='changes';btn('Kiểm tra lại').click();expect(btn('Thử lại')).to_be_visible()
        review_verdict='accept';btn('Thử lại').click();expect(find('#identity')).to_contain_text('Đã xong');click('#read-result');expect(find('#dialog .result').first).to_contain_text('Đã hoàn thành');click('#dismiss')
        btn('Hủy phiên').click();ok();expect(btn('Phiên mới')).to_be_visible();expect(find('#phase')).to_contain_text('Đã dừng')
        btn('Phiên mới').click()
        find('#goal').fill('Phân tích API và kiểm tra frontend')
        click('#auto-run')
        expect(find('#policy')).to_contain_text('Auto')
        expect(find('#identity')).to_contain_text('Chờ duyệt')
        expect(find('#identity')).to_contain_text('api-design-principles')
        expect(find('.task[value="T2"]')).to_contain_text('Chờ duyệt')
        click('.task[value="T2"]')
        expect(find('#identity')).to_contain_text('frontend-design')
        assert [r['mode'] for r in ctrl.state()['turns']] == ['work', 'work']
        btn('Hủy phiên').click();ok()
        btn('Phiên mới').click()
        plan_gate.set()
        find('#goal').fill('Phân tích hiệu năng API đồng thời tìm khoảng trống kiểm thử rồi tổng hợp báo cáo.')
        click('#auto-run')
        expect(find('#identity')).to_contain_text('Chờ duyệt')
        assert ctrl.state()['route']['semantic']
        assert [r['mode'] for r in ctrl.state()['turns']] == ['plan', 'work']
        btn('Hủy phiên').click();ok()
        click('#quit');ok();expect(find('#splash')).to_contain_text('đã tắt')
        assert all('expectedWorkspace' in p for p in payloads)
        print([p['action'] for p in payloads])
        print('PASSED')
    except Exception:
        print('Errors',errors);print(page.locator('body').inner_text()[:1800])
        raise
    finally:
        browser.close();server.shutdown();server.server_close();temp.cleanup()

