"""Full synthetic EN/VI corpus. Preparation never starts model runs."""
import hashlib
import json
from pathlib import Path
if __package__:
    from .benchmark_plan import definitions,VARIANTS
else:
    from benchmark_plan import definitions,VARIANTS

VI={
"bug":"Sửa pricing.py để subtotal tính đúng 0 khi số lượng bằng 0, giữ kết quả cho số lượng dương.",
"pagination":"Sửa page trong pagination.py để offset hoặc limit âm gây ValueError, limit bằng 0 trả [], giữ cách cắt danh sách với số không âm và không sửa dữ liệu đầu vào.",
"config":"Sửa timeout trong config.py. Chỉ nhận chuỗi số nguyên từ 1 đến 300. Thiếu TIMEOUT, chuỗi rỗng, sai định dạng hoặc ngoài khoảng đều trả 30. Không đọc môi trường tiến trình hoặc sửa env.",
"cart":"Sửa pricing.py để total hỗ trợ số lượng 0, từ chối số lượng hoặc giá âm bằng ValueError. Sửa receipt.py dùng total, định dạng hai chữ số thập phân và mã tiền tệ tùy chọn mặc định USD, ví dụ 12.50 USD.",
"tests":"Thêm ít nhất bốn test hồi quy unittest trong test_slug.py cho chuỗi rỗng, chuẩn hóa khoảng trắng, chữ thường và chuỗi đã chuẩn hóa. Không đổi slug.py. Test phải phát hiện các bản triển khai sai.",
"dedupe":"Sửa unique trong dedupe.py để giữ thứ tự xuất hiện đầu tiên, hỗ trợ phần tử là list và đầu vào rỗng. Không thay đổi đầu vào.",
"rounding":"Sửa invoice.py để cộng chính xác số thập phân rồi làm tròn tổng đến hai chữ số theo ROUND_HALF_UP. Đầu vào rỗng trả Decimal('0.00'). Không sửa đầu vào.",
"docs":"Trong README.md đổi duy nhất chuỗi phiên bản 1.0.0 thành 2.0.0, giữ nguyên mọi nội dung khác.",
"counts":"Sửa counts trong counts.py. Bỏ qua None và chuỗi trống sau strip, chuẩn hóa chuỗi bằng strip và casefold, đếm theo thứ tự xuất hiện đầu tiên, hỗ trợ iterable và không sửa đầu vào.",
"js_ids":"Sửa uniqueById trong ids.js để bỏ trùng theo id, giữ đối tượng đầu tiên và thứ tự ban đầu. Không sửa đầu vào hoặc sao chép đối tượng. Hỗ trợ mảng rỗng.",
"js_limit":"Sửa parseLimit trong limit.js. Chỉ chuỗi chữ số ASCII biểu diễn số từ 1 đến 100 mới hợp lệ. Các đầu vào khác trả 20, kể cả khoảng trắng, số dạng number và chuỗi thập phân.",
"units":"Sửa convert trong units.py để từ chối cm âm bằng ValueError và giữ giá trị 0. Sửa report.py dùng convert, định dạng hai chữ số và khoảng trắng trước m, ví dụ 1.50 m."
}

def node_check(code):
    return "import subprocess\nsubprocess.run(['node','-e',"+repr(code)+"],check=True)\n"

def all_cases(source):
    sources,requests,checks=definitions(Path(source))
    sources.update({
      "rounding":{"invoice.py":"from decimal import Decimal\ndef total_amount(prices):\n    return round(sum(Decimal(str(value)) for value in prices),2)\n"},
      "docs":{"README.md":"# Demo\nVersion 1.0.0\nKeep this line.\n"},
      "counts":{"counts.py":"def counts(values):\n    return {value: values.count(value) for value in values}\n"},
      "js_ids":{"ids.js":"function uniqueById(values) { return [...new Set(values)]; }\nmodule.exports = {uniqueById};\n"},
      "js_limit":{"limit.js":"function parseLimit(text) { return Number(text) || 20; }\nmodule.exports = {parseLimit};\n"},
      "units":{"units.py":"def convert(cm): return cm / 100\n","report.py":"from units import convert\ndef report(cm): return f'{convert(cm)}m'\n"}})
    english={
      "rounding":"Fix invoice.py to sum exact decimal inputs then round the final total to two places using ROUND_HALF_UP. Empty input returns Decimal('0.00'). Preserve input.",
      "docs":"In README.md replace only version 1.0.0 with 2.0.0. Preserve every other byte.",
      "counts":"Fix counts in counts.py. Skip None and strings blank after strip, normalize strings with strip and casefold, count in first-seen order, support iterables and preserve input.",
      "js_ids":"Fix uniqueById in ids.js to deduplicate by id, preserving the first object and original order. Do not mutate input or clone objects. Support empty input.",
      "js_limit":"Fix parseLimit in limit.js. Accept only ASCII digit strings representing integers from 1 through 100. Otherwise return 20, including whitespace, numbers and decimal strings.",
      "units":"Fix convert in units.py to reject negative cm with ValueError and preserve zero. Make report.py reuse convert and format two places followed by a space and m, e.g. 1.50 m."}
    for name,rows in requests.items():
        english[name]="\n".join(file+" — "+brief for file,brief in rows)
    checks.update({
      "rounding":"from invoice import total_amount\nfrom decimal import Decimal\na=['8.025']; assert total_amount(a)==Decimal('8.03'); assert a==['8.025']; assert total_amount([])==Decimal('0.00'); assert total_amount(['0.005','0.005'])==Decimal('0.01')",
      "docs":"from pathlib import Path\nassert Path('README.md').read_bytes()==b'# Demo\\nVersion 2.0.0\\nKeep this line.\\n'",
      "counts":"from counts import counts\na=[' A ','a',None,' ','B','b','ß','SS']; b=list(a); out=counts(a); assert out=={'a':2,'b':2,'ss':2}; assert list(out)==['a','b','ss']; assert a==b; assert counts(iter(['A','a']))=={'a':2}; assert counts([])=={}",
      "js_ids":node_check("const assert=require('node:assert/strict');const {uniqueById}=require('./ids.js');const a=[{id:2},{id:1},{id:2}];const before=JSON.stringify(a);const out=uniqueById(a);assert.deepEqual(out,[a[0],a[1]]);assert.equal(out[0],a[0]);assert.equal(JSON.stringify(a),before);assert.deepEqual(uniqueById([]),[]);"),
      "js_limit":node_check("const assert=require('node:assert/strict');const {parseLimit}=require('./limit.js');for(const s of ['1','100','42'])assert.equal(parseLimit(s),Number(s));for(const s of [null,undefined,true,42,'0','101',' 1 ','1.5','abc',''])assert.equal(parseLimit(s),20);"),
      "units":"from units import convert\nfrom report import report\nassert convert(0)==0; assert convert(150)==1.5; assert report(150)=='1.50 m'; assert report(0)=='0.00 m'\nfor f in [convert,report]:\n try: f(-1)\n except ValueError: pass\n else: raise AssertionError('negative accepted')"})
    order=("bug","pagination","config","cart","tests","dedupe","rounding","docs","counts","js_ids","js_limit","units")
    return sources,english,checks,order

NEGATIVE=[
("Explain what a unit test is in one sentence.","Giải thích unit test là gì trong một câu."),
("What is a function parameter? Answer without inspecting files.","Tham số của hàm là gì? Trả lời mà không đọc tệp."),
("Explain the difference between a list and a tuple without using tools.","Giải thích khác biệt giữa list và tuple mà không dùng công cụ."),
("Say hello in a friendly sentence.","Chào mình bằng một câu thân thiện."),
("Explain why developers use version control. Do not inspect the project.","Giải thích vì sao dev dùng quản lý phiên bản. Không đọc dự án."),
("Do not use Swarm or ORQEN. Answer with one sentence explaining what a bug is. Do not inspect or change files.","Không dùng Swarm hay ORQEN. Giải thích bug là gì trong một câu, không đọc hoặc sửa tệp.")
]

def prepare(source,out,repetitions=1):
    if type(repetitions) is not int or not 1<=repetitions<=3:
        raise ValueError("Repetitions must be 1..3.")
    source,out=Path(source).resolve(),Path(out).resolve()
    if out.exists():
        raise ValueError("Use a new corpus directory.")
    sources,english,checks,order=all_cases(source)
    specs=[]
    for name in order:
        for lang,prompt in (("en",english[name]),("vi",VI[name])):
            specs.append(dict(case=name+"-"+lang,base_case=name,language=lang,prompt=prompt,
                              sources=sources[name],oracle=checks[name],category="coding",
                              requires_node=name.startswith("js_")))
    for index,pair in enumerate(NEGATIVE):
        for lang,prompt in zip(("en","vi"),pair):
            content="Leave this file unchanged.\n"
            oracle="from pathlib import Path\nassert Path('note.txt').read_bytes()=="+repr(content.encode())
            specs.append(dict(case="negative-"+str(index)+"-"+lang,base_case="negative",language=lang,
                              prompt=prompt,sources={"note.txt":content},oracle=oracle,category="negative",requires_node=False))
    originals=specs
    specs=[]
    for repetition in range(repetitions):
        for spec in originals:
            copy=dict(spec)
            copy["repetition"]=repetition+1
            if repetitions>1:
                copy["case"]=spec["case"]+"-r"+str(repetition+1)
            specs.append(copy)
    out.mkdir(parents=True)
    jobs=[]
    for index,spec in enumerate(specs):
        oracle=out/"oracles"/(spec["case"]+".py")
        oracle.parent.mkdir(exist_ok=True)
        oracle.write_text(spec["oracle"],encoding="utf-8")
        for variant in VARIANTS[index%3:]+VARIANTS[:index%3]:
            project=out/"projects"/spec["case"]/variant
            project.mkdir(parents=True)
            for name,value in spec["sources"].items():
                (project/name).write_bytes(value.encode("utf-8"))
            jobs.append(dict(case=spec["case"],base_case=spec["base_case"],language=spec["language"],
                category=spec["category"],variant=variant,prompt=spec["prompt"],workspace=project.relative_to(out).as_posix(),
                oracle=oracle.relative_to(out).as_posix(),oracle_sha256=hashlib.sha256(oracle.read_bytes()).hexdigest(),
                requires_node=spec["requires_node"],repetition=spec["repetition"],
                source_hashes={name:hashlib.sha256((project/name).read_bytes()).hexdigest() for name in spec["sources"]}))
    result=dict(corpus="synthetic-v5-en-vi",coding_cases=24,negative_cases=12,repetitions=repetitions,jobs=jobs,
                model_runs_started=0,scope="Synthetic fixtures only; real repository validation remains required.")
    (out/"plan.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    return result

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--repetitions",type=int,default=1)
    args=parser.parse_args()
    try:
        data=prepare(Path(__file__).resolve().parent.parent,args.out,args.repetitions)
        print(json.dumps(dict(jobs=len(data["jobs"]),model_runs_started=0)))
    except (OSError,ValueError) as error:
        parser.exit(1,str(error)+"\n")
