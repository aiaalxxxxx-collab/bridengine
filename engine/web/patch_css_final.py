import re

path = "engine/web/cssparser.py"
with open(path, "r", encoding="utf-8") as f:
    code = f.read()

# 1. Selector.__post_init__: auto-parse raw into tag/id/classes
pi = '\n    def __post_init__(self):\n        if self.raw and not self.tag and not self.id_sel and not self.classes:\n            raw = self.raw.strip()\n            m = re.search(r"#([\\w-]+)", raw)\n            if m: self.id_sel = m.group(1)\n            self.classes = re.findall(r"\\.([\\w-]+)", raw)\n            m = re.match(r"^([a-zA-Z][\\w-]*)", raw)\n            if m: self.tag = m.group(1)\n'
code = code.replace("    attrs: Dict[str, str] = field(default_factory=dict)\n", "    attrs: Dict[str, str] = field(default_factory=dict)\n" + pi, 1)

# 2. Return Specificity object
code = code.replace("        return (a + pa, b + pb, c + pc)", "        return Specificity(a + pa, b + pb, c + pc)", 1)

# 3. CSSRule.selectors property
sp = '\n    @property\n    def selectors(self):\n        return self.selector if isinstance(self.selector, list) else [self.selector]\n'
code = code.replace('    media_query: str = ""', '    media_query: str = ""\n' + sp, 1)

# 4. StyleSheet.__len__ etc
sm = '\n    def __len__(self): return len(self.rules)\n    def __getitem__(self, i): return self.rules[i]\n    def __iter__(self): return iter(self.rules)\n'
code = code.replace("        return len(self.rules)\n", "        return len(self.rules)\n" + sm, 1)

# 5. Remove old Specificity, add before Selector
i = code.find("\nclass Specificity:")
if i >= 0: code = code[:i].rstrip() + "\n"

spec = '\n\nclass Specificity:\n    __slots__ = ("a", "b", "c")\n    def __init__(self, a=0, b=0, c=0): self.a, self.b, self.c = a, b, c\n    def __gt__(self, o): return (self.a, self.b, self.c) > (o.a, o.b, o.c)\n    def __lt__(self, o): return (self.a, self.b, self.c) < (o.a, o.b, o.c)\n    def __ge__(self, o): return (self.a, self.b, self.c) >= (o.a, o.b, o.c)\n    def __le__(self, o): return (self.a, self.b, self.c) <= (o.a, o.b, o.c)\n    def __eq__(self, o): return (self.a, self.b, self.c) == (o.a, o.b, o.c)\n    def __repr__(self): return f"Specificity({self.a},{self.b},{self.c})"\n\n'
code = code.replace("@dataclass\nclass Selector:", spec + "@dataclass\nclass Selector:", 1)

# 6. Fix StyleResolver._match_rules
old_mr = "    def _match_rules(self, node):\n        matched = []\n        if not hasattr(node, 'tag'): return matched\n        for rule in self.rules:\n            for sel in rule.selectors:\n                if self._matches(node, sel):\n                    spec = sel.specificity\n                    score = spec.a * 10000 + spec.b * 100 + spec.c\n                    matched.append((score, dict(rule.declarations)))\n        return matched"
new_mr = "    def _match_rules(self, node):\n        matched = []\n        for rule in self.rules:\n            for sel in rule.selectors:\n                if sel.matches(node):\n                    sp = sel.specificity\n                    score = sp.a * 10000 + sp.b * 100 + sp.c\n                    matched.append((score, dict(rule.declarations)))\n        return matched"
code = code.replace(old_mr, new_mr, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(code)
print("PATCHED OK")
