import unittest
from scripts.benchmark_profiles import catalog_paths, normalized

class ProfileAuditTests(unittest.TestCase):
    def test_resolves_root_aliases(self):
        tick=chr(96)
        text="- "+tick+"r0"+tick+" = "+tick+"C:/profiles/v5/skills"+tick+"\n- orqen: (file: r0/orqen/SKILL.md)"
        self.assertEqual(catalog_paths([{"content":text}]),{normalized("C:/profiles/v5/skills/orqen/SKILL.md")})

    def test_unknown_alias_is_not_evidence(self):
        self.assertEqual(catalog_paths([{"content":"- orqen: (file: r9/orqen/SKILL.md)"}]),set())

    def test_absolute_registration(self):
        self.assertIn(normalized("D:/pack/swarm/SKILL.md"),
                      catalog_paths([{"content":"- swarm: (file: D:/pack/swarm/SKILL.md)"}]))

    def test_path_mention_is_not_registration(self):
        self.assertEqual(catalog_paths([{"content":"Might read C:/pack/orqen/SKILL.md"}]),set())

if __name__=="__main__":
    unittest.main()
