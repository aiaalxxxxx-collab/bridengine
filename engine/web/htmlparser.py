"""BOSS 29: HTML PARSER — Tokenizer + Tree Builder + DOM."""
import re, logging, html as html_module
from typing import Optional, List, Dict
from enum import Enum
from dataclasses import dataclass, field
log = logging.getLogger("web.html")

VOID_ELEMENTS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr"
})
RAW_TEXT_ELEMENTS = frozenset({"script", "style", "textarea", "title"})
FORMATTING_ELEMENTS = frozenset({
    "a", "b", "big", "code", "em", "font", "i", "nobr",
    "s", "small", "strike", "strong", "tt", "u"
})
BLOCK_ELEMENTS = frozenset({
    "address", "article", "aside", "blockquote", "details", "dialog",
    "dd", "div", "dl", "dt", "fieldset", "figcaption", "figure",
    "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header",
    "hgroup", "hr", "li", "main", "nav", "ol", "p", "pre", "section",
    "summary", "table", "ul"
})
AUTO_CLOSE_P = BLOCK_ELEMENTS


class NodeType(Enum):
    DOCUMENT = "document"
    DOCTYPE = "doctype"
    ELEMENT = "element"
    TEXT = "text"
    COMMENT = "comment"
    CDATA = "cdata"


class DOMNode:
    """DOM node — element, text, comment, or document."""
    __slots__ = ("node_type", "tag", "attributes", "children",
                 "text", "parent", "_id_cache")

    def __init__(self, node_type, tag="", attributes=None, text=""):
        self.node_type = node_type
        self.tag = tag.lower() if tag else ""
        self.attributes = attributes or {}
        self.children = []
        self.text = text
        self.parent = None
        self._id_cache = None

    def append_child(self, child):
        child.parent = self
        self.children.append(child)
        return child

    def remove_child(self, child):
        if child in self.children:
            self.children.remove(child)
            child.parent = None

    @property
    def id(self):
        return self.attributes.get("id", "")

    @property
    def class_list(self):
        return self.attributes.get("class", "").split()

    @property
    def tag_name(self):
        return self.tag

    @property
    def inner_text(self):
        if self.node_type == NodeType.TEXT:
            return self.text
        return "".join(c.inner_text for c in self.children)

    @property
    def inner_html(self):
        return "".join(c.serialize() for c in self.children)

    def get_attribute(self, name):
        return self.attributes.get(name)

    def has_attribute(self, name):
        return name in self.attributes

    def set_attribute(self, name, value):
        self.attributes[name] = value

    def get_elements_by_tag(self, tag):
        tag = tag.lower()
        results = []
        if self.tag == tag:
            results.append(self)
        for c in self.children:
            results.extend(c.get_elements_by_tag(tag))
        return results

    def get_element_by_id(self, eid):
        if self.id == eid:
            return self
        for c in self.children:
            r = c.get_element_by_id(eid)
            if r:
                return r
        return None

    def query_selector(self, selector):
        results = self.query_selector_all(selector)
        return results[0] if results else None

    def query_selector_all(self, selector):
        results = []
        self._match_selector(selector.strip(), results)
        return results

    def _match_selector(self, sel, results):
        if self._matches(sel):
            results.append(self)
        for c in self.children:
            c._match_selector(sel, results)

    def _matches(self, sel):
        if self.node_type != NodeType.ELEMENT:
            return False
        if sel.startswith("#"):
            return self.id == sel[1:]
        if sel.startswith("."):
            return sel[1:] in self.class_list
        if "." in sel:
            t, cls = sel.split(".", 1)
            return (not t or self.tag == t) and cls in self.class_list
        if "#" in sel:
            t, eid = sel.split("#", 1)
            return (not t or self.tag == t) and self.id == eid
        return self.tag == sel

    def serialize(self):
        if self.node_type == NodeType.TEXT:
            return self.text
        if self.node_type == NodeType.COMMENT:
            return "<!--" + self.text + "-->"
        if self.node_type == NodeType.DOCTYPE:
            return "<!DOCTYPE " + self.tag + ">"
        if self.node_type == NodeType.DOCUMENT:
            return "".join(c.serialize() for c in self.children)
        attrs = ""
        for k, v in self.attributes.items():
            if v is None or v == "":
                attrs += " " + k
            else:
                attrs += " " + k + '="' + v + '"'
        if self.tag in VOID_ELEMENTS:
            return "<" + self.tag + attrs + ">"
        inner = "".join(c.serialize() for c in self.children)
        return "<" + self.tag + attrs + ">" + inner + "</" + self.tag + ">"

    @property
    def element_count(self):
        count = 1 if self.node_type == NodeType.ELEMENT else 0
        for c in self.children:
            count += c.element_count
        return count

    def __repr__(self):
        if self.node_type == NodeType.TEXT:
            return "Text(" + repr(self.text[:30]) + ")"
        if self.node_type == NodeType.ELEMENT:
            return "<" + self.tag + "> (" + str(len(self.children)) + " children)"
        return self.node_type.value + "(" + self.tag + ")"


class Document(DOMNode):
    """Root document node."""
    def __init__(self):
        super().__init__(NodeType.DOCUMENT)
        self.doctype = None

    @property
    def html(self):
        for c in self.children:
            if c.node_type == NodeType.ELEMENT and c.tag == "html":
                return c
        return None

    @property
    def head(self):
        h = self.html
        if h:
            for c in h.children:
                if c.node_type == NodeType.ELEMENT and c.tag == "head":
                    return c
        return None

    @property
    def body(self):
        h = self.html
        if h:
            for c in h.children:
                if c.node_type == NodeType.ELEMENT and c.tag == "body":
                    return c
        return None

    @property
    def title(self):
        hd = self.head
        if hd:
            for c in hd.children:
                if c.tag == "title":
                    return c.inner_text
        return ""

    @property
    def scripts(self):
        return [n.inner_text for n in self.get_elements_by_tag("script")
                if n.inner_text.strip()]

    @property
    def styles(self):
        return [n.inner_text for n in self.get_elements_by_tag("style")
                if n.inner_text.strip()]

    @property
    def links(self):
        results = []
        for a in self.get_elements_by_tag("a"):
            href = a.get_attribute("href")
            if href:
                results.append({"href": href, "text": a.inner_text.strip()})
        return results


class TokenType(Enum):
    DOCTYPE = "doctype"
    TAG_OPEN = "tag_open"
    TAG_CLOSE = "tag_close"
    TAG_SELF_CLOSE = "tag_self_close"
    TEXT = "text"
    COMMENT = "comment"
    CDATA = "cdata"
    EOF = "eof"


@dataclass
class Token:
    type: TokenType
    tag: str = ""
    attributes: Dict[str, str] = field(default_factory=dict)
    text: str = ""

class HTMLTokenizer:
    """HTML5-like tokenizer."""

    _TAG_RE = re.compile(
        r'<(!DOCTYPE\s+[^>]*|!--.*?--|!\[CDATA\[.*?\]\]|'
        r'/\s*([a-zA-Z][a-zA-Z0-9-]*)\s*|'
        r'([a-zA-Z][a-zA-Z0-9-]*)([^>]*?)(/?))\s*>',
        re.DOTALL | re.IGNORECASE)

    _ATTR_RE = re.compile(
        r"""([a-zA-Z_:][\w:.-]*)\s*(?:=\s*(?:"([^"]*)"|'([^']*)'|(\S+)))?""")

    _ENTITY_RE = re.compile(r'&(#x[0-9a-fA-F]+|#[0-9]+|[a-zA-Z]+);?')

    def tokenize(self, html_str):
        tokens = []
        pos = 0
        while pos < len(html_str):
            m = self._TAG_RE.search(html_str, pos)
            if not m:
                t = html_str[pos:]
                if t:
                    tokens.append(Token(TokenType.TEXT, text=self._decode_entities(t)))
                break
            if m.start() > pos:
                t = html_str[pos:m.start()]
                if t:
                    tokens.append(Token(TokenType.TEXT, text=self._decode_entities(t)))
            inner = m.group(1) or ""
            if inner.upper().startswith("!DOCTYPE"):
                tokens.append(Token(TokenType.DOCTYPE, tag=inner[8:].strip().lower()))
            elif inner.startswith("!--"):
                c = inner[3:]
                if c.endswith("--"):
                    c = c[:-2]
                tokens.append(Token(TokenType.COMMENT, text=c))
            elif inner.startswith("![CDATA["):
                c = inner[8:]
                if c.endswith("]]"):
                    c = c[:-2]
                tokens.append(Token(TokenType.CDATA, text=c))
            elif m.group(2):
                tokens.append(Token(TokenType.TAG_CLOSE, tag=m.group(2).lower()))
            elif m.group(3):
                tag = m.group(3).lower()
                attrs = self._parse_attributes(m.group(4) or "")
                if m.group(5) == "/" or tag in VOID_ELEMENTS:
                    tokens.append(Token(TokenType.TAG_SELF_CLOSE, tag=tag, attributes=attrs))
                else:
                    tokens.append(Token(TokenType.TAG_OPEN, tag=tag, attributes=attrs))
                if tag in RAW_TEXT_ELEMENTS and m.group(5) != "/":
                    end_pat = re.compile(r'</' + tag + r'\s*>', re.IGNORECASE)
                    end_m = end_pat.search(html_str, m.end())
                    if end_m:
                        raw = html_str[m.end():end_m.start()]
                        tokens.append(Token(TokenType.TEXT, text=raw))
                        tokens.append(Token(TokenType.TAG_CLOSE, tag=tag))
                        pos = end_m.end()
                        continue
            pos = m.end()
        tokens.append(Token(TokenType.EOF))
        return tokens

    def _parse_attributes(self, attr_str):
        attrs = {}
        for m in self._ATTR_RE.finditer(attr_str):
            name = m.group(1).lower()
            value = (m.group(2) if m.group(2) is not None
                     else m.group(3) if m.group(3) is not None
                     else m.group(4) if m.group(4) is not None
                     else "")
            attrs[name] = self._decode_entities(value)
        return attrs

    def _decode_entities(self, text):
        def repl(m):
            e = m.group(1)
            if e.startswith("#x"):
                try:
                    return chr(int(e[2:], 16))
                except Exception:
                    return m.group(0)
            elif e.startswith("#"):
                try:
                    return chr(int(e[1:]))
                except Exception:
                    return m.group(0)
            else:
                try:
                    return html_module.unescape("&" + e + ";")
                except Exception:
                    return m.group(0)
        return self._ENTITY_RE.sub(repl, text)


class HTMLParser:
    """HTML tree builder with error recovery."""
    def __init__(self):
        self.tokenizer = HTMLTokenizer()

    def parse(self, html_str):
        tokens = self.tokenizer.tokenize(html_str)
        doc = Document()
        stack = [doc]
        for tok in tokens:
            cur = stack[-1]
            if tok.type == TokenType.DOCTYPE:
                doc.doctype = tok.tag
                doc.append_child(DOMNode(NodeType.DOCTYPE, tag=tok.tag))
            elif tok.type == TokenType.TEXT:
                if tok.text.strip() or (cur.tag in RAW_TEXT_ELEMENTS):
                    cur.append_child(DOMNode(NodeType.TEXT, text=tok.text))
            elif tok.type == TokenType.COMMENT:
                cur.append_child(DOMNode(NodeType.COMMENT, text=tok.text))
            elif tok.type == TokenType.CDATA:
                cur.append_child(DOMNode(NodeType.TEXT, text=tok.text))
            elif tok.type == TokenType.TAG_SELF_CLOSE:
                cur.append_child(DOMNode(NodeType.ELEMENT, tag=tok.tag,
                                         attributes=tok.attributes))
            elif tok.type == TokenType.TAG_OPEN:
                if tok.tag in AUTO_CLOSE_P and cur.tag == "p":
                    stack.pop()
                    cur = stack[-1]
                if tok.tag in FORMATTING_ELEMENTS and cur.tag == tok.tag:
                    stack.pop()
                    cur = stack[-1]
                if tok.tag == "head" and cur.tag != "html":
                    cur = self._ensure(stack, doc, "html")
                elif tok.tag == "body":
                    self._ensure(stack, doc, "html")
                    if stack[-1].tag == "head":
                        stack.pop()
                    cur = stack[-1]
                node = DOMNode(NodeType.ELEMENT, tag=tok.tag,
                               attributes=tok.attributes)
                cur.append_child(node)
                stack.append(node)
            elif tok.type == TokenType.TAG_CLOSE:
                for i in range(len(stack) - 1, 0, -1):
                    if stack[i].tag == tok.tag:
                        while len(stack) > i:
                            stack.pop()
                        break
            elif tok.type == TokenType.EOF:
                break
        return doc

    def _ensure(self, stack, doc, tag):
        for c in doc.children:
            if c.node_type == NodeType.ELEMENT and c.tag == tag:
                if stack[-1] != c:
                    stack.append(c)
                return c
        node = DOMNode(NodeType.ELEMENT, tag=tag)
        doc.append_child(node)
        stack.append(node)
        return node
