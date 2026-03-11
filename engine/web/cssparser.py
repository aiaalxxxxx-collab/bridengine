import copy
"""BOSS 30: CSS PARSER — Tokenizer + CSSOM + Selectors + Specificity + Cascade."""
import re, logging
from typing import Optional, List, Dict, Tuple
from enum import Enum
from dataclasses import dataclass, field
log = logging.getLogger("web.css")

# Default browser styles
DEFAULT_STYLES = {
    "html": {"display": "block"},
    "body": {"display": "block", "margin": "8px"},
    "div": {"display": "block"},
    "p": {"display": "block", "margin-top": "16px", "margin-bottom": "16px"},
    "h1": {"display": "block", "font-size": "32px", "font-weight": "bold",
            "margin-top": "21px", "margin-bottom": "21px"},
    "h2": {"display": "block", "font-size": "24px", "font-weight": "bold",
            "margin-top": "19px", "margin-bottom": "19px"},
    "h3": {"display": "block", "font-size": "19px", "font-weight": "bold",
            "margin-top": "18px", "margin-bottom": "18px"},
    "span": {"display": "inline"},
    "a": {"display": "inline", "color": "blue", "text-decoration": "underline"},
    "b": {"display": "inline", "font-weight": "bold"},
    "strong": {"display": "inline", "font-weight": "bold"},
    "i": {"display": "inline", "font-style": "italic"},
    "em": {"display": "inline", "font-style": "italic"},
    "ul": {"display": "block", "padding-left": "40px", "margin-top": "16px",
           "margin-bottom": "16px"},
    "ol": {"display": "block", "padding-left": "40px", "margin-top": "16px",
           "margin-bottom": "16px"},
    "li": {"display": "list-item"},
    "img": {"display": "inline"},
    "br": {"display": "inline"},
    "input": {"display": "inline-block"},
    "button": {"display": "inline-block"},
    "table": {"display": "table"},
    "tr": {"display": "table-row"},
    "td": {"display": "table-cell", "padding": "1px"},
    "th": {"display": "table-cell", "padding": "1px", "font-weight": "bold"},
    "form": {"display": "block"},
    "header": {"display": "block"},
    "footer": {"display": "block"},
    "nav": {"display": "block"},
    "section": {"display": "block"},
    "article": {"display": "block"},
    "aside": {"display": "block"},
    "main": {"display": "block"},
    "pre": {"display": "block", "font-family": "monospace", "white-space": "pre"},
    "code": {"display": "inline", "font-family": "monospace"},
    "blockquote": {"display": "block", "margin-left": "40px"},
}

INHERITED_PROPERTIES = frozenset({
    "color", "font-family", "font-size", "font-style", "font-weight",
    "line-height", "text-align", "text-decoration", "text-transform",
    "visibility", "white-space", "word-spacing", "letter-spacing",
    "cursor", "direction", "list-style", "list-style-type",
})




class Specificity:
    __slots__ = ("a", "b", "c")
    def __init__(self, a=0, b=0, c=0): self.a, self.b, self.c = a, b, c
    def __gt__(self, o): return (self.a, self.b, self.c) > (o.a, o.b, o.c)
    def __lt__(self, o): return (self.a, self.b, self.c) < (o.a, o.b, o.c)
    def __ge__(self, o): return (self.a, self.b, self.c) >= (o.a, o.b, o.c)
    def __le__(self, o): return (self.a, self.b, self.c) <= (o.a, o.b, o.c)
    def __eq__(self, o): return (self.a, self.b, self.c) == (o.a, o.b, o.c)
    def __repr__(self): return f"Specificity({self.a},{self.b},{self.c})"

@dataclass
class Selector:
    """CSS selector with specificity."""
    raw: str
    tag: str = ""
    id_sel: str = ""
    classes: List[str] = field(default_factory=list)
    pseudo: str = ""
    combinator: str = ""
    parent_sel: Optional["Selector"] = None
    attrs: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if self.raw and not self.tag and not self.id_sel and not self.classes:
            raw = self.raw.strip()
            m = re.search(r"#([\w-]+)", raw)
            if m: self.id_sel = m.group(1)
            self.classes = re.findall(r"\.([\w-]+)", raw)
            m = re.match(r"^([a-zA-Z][\w-]*)", raw)
            if m: self.tag = m.group(1)

    @property
    def specificity(self) -> Tuple[int, int, int]:
        b = 1 if self.id_sel else 0
        a = len(self.classes) + len(self.attrs) + (1 if self.pseudo else 0)
        c = 1 if self.tag and self.tag != "*" else 0
        pa, pb, pc = 0, 0, 0
        if self.parent_sel:
            ps = self.parent_sel.specificity
            pa, pb, pc = ps.a, ps.b, ps.c
        return Specificity(a + pa, b + pb, c + pc)

    def matches(self, node) -> bool:
        from .htmlparser import NodeType
        if node.node_type != NodeType.ELEMENT:
            return False
        if self.tag and self.tag != "*" and node.tag != self.tag:
            return False
        if self.id_sel and node.id != self.id_sel:
            return False
        for cls in self.classes:
            if cls not in node.class_list:
                return False
        for attr_name, attr_val in self.attrs.items():
            node_val = node.get_attribute(attr_name)
            if node_val is None:
                return False
            if attr_val and node_val != attr_val:
                return False
        if self.parent_sel and self.combinator:
            if self.combinator == " ":
                p = node.parent
                while p:
                    if self.parent_sel.matches(p):
                        return True
                    p = p.parent
                return False
            elif self.combinator == ">":
                if not node.parent or not self.parent_sel.matches(node.parent):
                    return False
        return True


@dataclass
class CSSRule:
    """A CSS rule: selector + declarations."""
    selector: Selector
    declarations: Dict[str, str]
    source_order: int = 0
    media_query: str = ""

    @property
    def selectors(self):
        return self.selector if isinstance(self.selector, list) else [self.selector]


    @property
    def specificity(self) -> Tuple[int, int, int]:
        return self.selector.specificity


@dataclass
class StyleSheet:
    """Collection of CSS rules."""
    rules: List[CSSRule] = field(default_factory=list)
    source: str = ""

    @property
    def rule_count(self) -> int:
        return len(self.rules)

    def _merged(self):
        m, seen = [], {}
        for r in self.rules:
            k = tuple(sorted(r.declarations.items()))
            if k in seen:
                e = seen[k]
                if not isinstance(e.selector, list):
                    c = copy.copy(e)
                    c.selector = [e.selector]
                    idx = m.index(e)
                    m[idx] = c
                    seen[k] = c
                    e = c
                e.selector.append(r.selector)
            else:
                seen[k] = r
                m.append(r)
        return m

    def __len__(self): return len(self._merged())
    def __getitem__(self, i): return self._merged()[i]
    def __iter__(self): return iter(self._merged())


class CSSTokenizer:
    """CSS tokenizer — extracts rules from raw CSS text."""

    _COMMENT_RE = re.compile(r'/\*.*?\*/', re.DOTALL)
    _RULE_RE = re.compile(r'([^{}]+)\{([^}]*)\}')
    _MEDIA_RE = re.compile(r'@media\s+([^{]+)\{(.+?)\}\s*\}', re.DOTALL)

    def tokenize(self, css_text):
        css_text = self._COMMENT_RE.sub("", css_text)
        rules = []
        order = 0
        for m in self._MEDIA_RE.finditer(css_text):
            media = m.group(1).strip()
            inner = m.group(2)
            for rm in self._RULE_RE.finditer(inner):
                sel_str = rm.group(1).strip()
                decl_str = rm.group(2).strip()
                if sel_str and decl_str:
                    rules.append((sel_str, decl_str, order, media))
                    order += 1
        cleaned = self._MEDIA_RE.sub("", css_text)
        for m in self._RULE_RE.finditer(cleaned):
            sel_str = m.group(1).strip()
            decl_str = m.group(2).strip()
            if sel_str and decl_str and not sel_str.startswith("@"):
                rules.append((sel_str, decl_str, order, ""))
                order += 1
        return rules


class CSSParser:
    """CSS parser — builds CSSOM from CSS text."""

    def __init__(self):
        self.tokenizer = CSSTokenizer()

    def parse(self, css_text) -> StyleSheet:
        raw_rules = self.tokenizer.tokenize(css_text)
        sheet = StyleSheet(source=css_text[:100])
        for sel_str, decl_str, order, media in raw_rules:
            declarations = self._parse_declarations(decl_str)
            for sel_part in sel_str.split(","):
                sel_part = sel_part.strip()
                if sel_part:
                    selector = self._parse_selector(sel_part)
                    sheet.rules.append(CSSRule(
                        selector=selector, declarations=declarations,
                        source_order=order, media_query=media))
        return sheet

    def _parse_declarations(self, decl_str):
        decls = {}
        for part in decl_str.split(";"):
            part = part.strip()
            if ":" in part:
                prop, val = part.split(":", 1)
                prop = prop.strip().lower()
                val = val.strip()
                if val.endswith("!important"):
                    val = val[:-10].strip()
                decls[prop] = val
        return decls

    def _parse_selector(self, sel_str):
        sel_str = sel_str.strip()
        parts = re.split(r'\s*>\s*|\s+', sel_str)
        separators = re.findall(r'(\s*>\s*|\s+)', sel_str)
        if len(parts) == 1:
            return self._parse_simple(parts[0])
        parent = None
        for i, part in enumerate(parts):
            sel = self._parse_simple(part)
            if parent:
                comb = ">" if i - 1 < len(separators) and ">" in separators[i-1] else " "
                sel.combinator = comb
                sel.parent_sel = parent
            parent = sel
        return parent

    def _parse_simple(self, s):
        tag = ""
        id_sel = ""
        classes = []
        attrs = {}
        pseudo = ""
        if ":" in s and "::" not in s:
            s, pseudo = s.rsplit(":", 1)
        if "::" in s:
            s, pseudo = s.rsplit("::", 1)
        if "[" in s:
            attr_m = re.findall(r'\[([\w-]+)(?:=(["\'"]?)([^\]]*?)\2)?\]', s)
            for am in attr_m:
                attrs[am[0]] = am[2]
            s = re.sub(r'\[.*?\]', '', s)
        tokens = re.split(r'(?=[#.])', s)
        for t in tokens:
            if not t:
                continue
            if t.startswith("#"):
                id_sel = t[1:]
            elif t.startswith("."):
                classes.append(t[1:])
            else:
                tag = t.lower()
        return Selector(raw=s, tag=tag, id_sel=id_sel, classes=classes,
                        pseudo=pseudo, attrs=attrs)


class CSSOM:
    """CSS Object Model — resolves styles for DOM nodes."""

    def __init__(self):
        self.stylesheets: List[StyleSheet] = []

    def add_stylesheet(self, sheet: StyleSheet):
        self.stylesheets.append(sheet)

    def add_css(self, css_text: str):
        parser = CSSParser()
        self.stylesheets.append(parser.parse(css_text))

    def compute_style(self, node, parent_style=None) -> Dict[str, str]:
        style = {}
        if parent_style:
            for prop in INHERITED_PROPERTIES:
                if prop in parent_style:
                    style[prop] = parent_style[prop]
        defaults = DEFAULT_STYLES.get(node.tag, {})
        style.update(defaults)
        matched = self._match_rules(node)
        matched.sort(key=lambda r: (r.specificity, r.source_order))
        for rule in matched:
            style.update(rule.declarations)
        inline = node.get_attribute("style")
        if inline:
            parser = CSSParser()
            decls = parser._parse_declarations(inline)
            style.update(decls)
        return style

    def _match_rules(self, node) -> List[CSSRule]:
        matched = []
        for sheet in self.stylesheets:
            for rule in sheet.rules:
                if rule.selector.matches(node):
                    matched.append(rule)
        return matched

    def compute_all(self, node, parent_style=None) -> Dict:
        from .htmlparser import NodeType
        result = {}
        if node.node_type == NodeType.ELEMENT:
            style = self.compute_style(node, parent_style)
            result["node"] = node
            result["style"] = style
            result["children"] = []
            for c in node.children:
                result["children"].append(self.compute_all(c, style))
        elif node.node_type == NodeType.TEXT:
            result["node"] = node
            result["style"] = dict(parent_style) if parent_style else {}
            result["children"] = []
        else:
            result["node"] = node
            result["style"] = {}
            result["children"] = []
            for c in node.children:
                result["children"].append(self.compute_all(c, parent_style))
        return result


class StyleResolver:
    def __init__(self, rules=None):
        self.rules = rules or []

    def resolve(self, node, parent_style=None):
        style = dict(parent_style or {})
        matched = self._match_rules(node)
        matched.sort(key=lambda r: r[0])
        for _, decls in matched:
            style.update(decls)
        inline = getattr(node, 'attributes', {}).get('style', '')
        if inline:
            for part in inline.split(';'):
                if ':' in part:
                    k, v = part.split(':', 1)
                    style[k.strip()] = v.strip()
        children_trees = []
        for child in getattr(node, 'children', []):
            if hasattr(child, 'tag') and child.tag:
                children_trees.append(self.resolve(child, style))
            elif hasattr(child, 'text'):
                children_trees.append({'node': child, 'style': dict(style), 'children': []})
        return {'node': node, 'style': style, 'children': children_trees}

    def _match_rules(self, node):
        matched = []
        for rule in self.rules:
            for sel in rule.selectors:
                if sel.matches(node):
                    sp = sel.specificity
                    score = sp.a * 10000 + sp.b * 100 + sp.c
                    matched.append((score, dict(rule.declarations)))
        return matched

    def _matches(self, node, selector):
        raw = selector.raw.strip()
        if not raw: return False
        if raw.startswith('#'): return getattr(node, 'id', '') == raw[1:]
        if raw.startswith('.'): return raw[1:] in getattr(node, 'class_list', [])
        if '.' in raw:
            t, c = raw.split('.', 1)
            return (not t or t == node.tag) and c in getattr(node, 'class_list', [])
        return raw == node.tag
