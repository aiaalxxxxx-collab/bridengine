"""BOSS 32: JS ENGINE — Mini JavaScript interpreter + DOM Bindings."""
import re, logging, json, time, math
from typing import Optional, List, Dict, Any, Callable
from enum import Enum
log = logging.getLogger("web.js")


class JSValue:
    """JavaScript value wrapper."""
    __slots__ = ("value", "type")

    def __init__(self, value=None, vtype="undefined"):
        self.value = value
        self.type = vtype

    @staticmethod
    def undefined():
        return JSValue(None, "undefined")

    @staticmethod
    def null():
        return JSValue(None, "null")

    @staticmethod
    def number(n):
        return JSValue(n, "number")

    @staticmethod
    def string(s):
        return JSValue(s, "string")

    @staticmethod
    def boolean(b):
        return JSValue(b, "boolean")

    @staticmethod
    def array(a):
        return JSValue(a, "array")

    @staticmethod
    def object(o):
        return JSValue(o, "object")

    @staticmethod
    def function(f):
        return JSValue(f, "function")

    def to_python(self):
        return self.value

    def to_bool(self):
        if self.type == "undefined" or self.type == "null":
            return False
        if self.type == "boolean":
            return self.value
        if self.type == "number":
            return self.value != 0
        if self.type == "string":
            return len(self.value) > 0
        return True

    def __repr__(self):
        if self.type == "string":
            return f"\"{self.value}\""
        if self.type == "undefined":
            return "undefined"
        if self.type == "null":
            return "null"
        return str(self.value)


class JSScope:
    """Variable scope with parent chain."""
    def __init__(self, parent=None):
        self.parent = parent
        self.variables: Dict[str, JSValue] = {}

    def get(self, name):
        if name in self.variables:
            return self.variables[name]
        if self.parent:
            return self.parent.get(name)
        return JSValue.undefined()

    def set(self, name, value):
        scope = self._find_scope(name)
        if scope:
            scope.variables[name] = value
        else:
            self.variables[name] = value

    def declare(self, name, value=None):
        self.variables[name] = value or JSValue.undefined()

    def _find_scope(self, name):
        if name in self.variables:
            return self
        if self.parent:
            return self.parent._find_scope(name)
        return None


class DOMBinding:
    """DOM API bindings for JavaScript — document.getElementById, etc."""
    def __init__(self, document=None):
        self.document = document
        self.event_listeners: Dict[str, List[Callable]] = {}
        self.alerts: List[str] = []
        self.console_log: List[str] = []
        self.timers: List[Dict] = []
        self.fetch_results: Dict[str, Any] = {}

    def bind(self, scope: JSScope):
        scope.declare("document", JSValue.object(self._make_document()))
        scope.declare("console", JSValue.object(self._make_console()))
        scope.declare("alert", JSValue.function(self._alert))
        scope.declare("setTimeout", JSValue.function(self._set_timeout))
        scope.declare("setInterval", JSValue.function(self._set_interval))
        scope.declare("JSON", JSValue.object(self._make_json()))
        scope.declare("Math", JSValue.object(self._make_math()))
        scope.declare("fetch", JSValue.function(self._fetch))
        scope.declare("window", JSValue.object({"location": {"href": "about:blank"}}))
        scope.declare("parseInt", JSValue.function(lambda args: JSValue.number(int(float(args[0].to_python())))))
        scope.declare("parseFloat", JSValue.function(lambda args: JSValue.number(float(args[0].to_python()))))

    def _make_document(self):
        return {
            "getElementById": self._get_element_by_id,
            "querySelector": self._query_selector,
            "querySelectorAll": self._query_selector_all,
            "createElement": self._create_element,
            "title": self.document.title if self.document else "",
            "body": self.document.body if self.document else None,
        }

    def _make_console(self):
        return {
            "log": lambda args: self.console_log.append(
                " ".join(str(a.to_python()) for a in args)),
            "warn": lambda args: self.console_log.append(
                "WARN: " + " ".join(str(a.to_python()) for a in args)),
            "error": lambda args: self.console_log.append(
                "ERROR: " + " ".join(str(a.to_python()) for a in args)),
        }

    def _make_json(self):
        return {
            "parse": lambda args: JSValue.object(json.loads(args[0].to_python())),
            "stringify": lambda args: JSValue.string(json.dumps(args[0].to_python())),
        }

    def _make_math(self):
        return {
            "PI": math.pi,
            "floor": lambda args: JSValue.number(math.floor(args[0].to_python())),
            "ceil": lambda args: JSValue.number(math.ceil(args[0].to_python())),
            "round": lambda args: JSValue.number(round(args[0].to_python())),
            "random": lambda args: JSValue.number(__import__("random").random()),
            "abs": lambda args: JSValue.number(abs(args[0].to_python())),
            "max": lambda args: JSValue.number(max(a.to_python() for a in args)),
            "min": lambda args: JSValue.number(min(a.to_python() for a in args)),
        }

    def _alert(self, args):
        msg = args[0].to_python() if args else ""
        self.alerts.append(str(msg))
        return JSValue.undefined()

    def _get_element_by_id(self, args):
        if not self.document or not args:
            return JSValue.null()
        eid = args[0].to_python()
        node = self.document.get_element_by_id(eid)
        return JSValue.object(self._wrap_node(node)) if node else JSValue.null()

    def _query_selector(self, args):
        if not self.document or not args:
            return JSValue.null()
        sel = args[0].to_python()
        node = self.document.query_selector(sel)
        return JSValue.object(self._wrap_node(node)) if node else JSValue.null()

    def _query_selector_all(self, args):
        if not self.document or not args:
            return JSValue.array([])
        sel = args[0].to_python()
        nodes = self.document.query_selector_all(sel)
        return JSValue.array([JSValue.object(self._wrap_node(n)) for n in nodes])

    def _create_element(self, args):
        if not args:
            return JSValue.null()
        tag = args[0].to_python()
        from .htmlparser import DOMNode, NodeType
        node = DOMNode(NodeType.ELEMENT, tag=tag)
        return JSValue.object(self._wrap_node(node))

    def _wrap_node(self, node):
        if not node:
            return None
        return {
            "_node": node,
            "tagName": node.tag.upper() if node.tag else "",
            "id": node.id,
            "className": " ".join(node.class_list),
            "innerHTML": node.inner_html,
            "innerText": node.inner_text,
            "textContent": node.inner_text,
            "getAttribute": lambda args: JSValue.string(
                node.get_attribute(args[0].to_python()) or ""),
            "setAttribute": lambda args: (
                node.set_attribute(args[0].to_python(), args[1].to_python()),
                JSValue.undefined())[1],
            "addEventListener": lambda args: self._add_event_listener(
                node, args[0].to_python(), args[1].to_python()),
            "children": [self._wrap_node(c) for c in node.children
                         if hasattr(c, "tag") and c.tag],
        }

    def _add_event_listener(self, node, event, handler):
        key = f"{id(node)}_{event}"
        if key not in self.event_listeners:
            self.event_listeners[key] = []
        self.event_listeners[key].append(handler)
        return JSValue.undefined()

    def _set_timeout(self, args):
        if len(args) >= 2:
            self.timers.append({
                "type": "timeout", "callback": args[0].to_python(),
                "delay": args[1].to_python(), "created": time.time()})
        return JSValue.number(len(self.timers))

    def _set_interval(self, args):
        if len(args) >= 2:
            self.timers.append({
                "type": "interval", "callback": args[0].to_python(),
                "delay": args[1].to_python(), "created": time.time()})
        return JSValue.number(len(self.timers))

    def _fetch(self, args):
        url = args[0].to_python() if args else ""
        result = self.fetch_results.get(url, {"status": 200, "body": ""})
        return JSValue.object({
            "ok": result.get("status", 200) < 400,
            "status": result.get("status", 200),
            "json": lambda a: JSValue.object(json.loads(result.get("body", "{}"))),
            "text": lambda a: JSValue.string(result.get("body", "")),
        })


class JSRuntime:
    """Mini JS interpreter — executes basic JavaScript statements."""

    _VAR_RE = re.compile(r"(?:var|let|const)\s+(\w+)\s*=\s*(.+?)\s*;")
    _ASSIGN_RE = re.compile(r"(\w+)\s*=\s*(.+?)\s*;")
    _CALL_RE = re.compile(r"(\w+(?:\.\w+)*)\((.*)\)\s*;?")
    _IF_RE = re.compile(r"if\s*\((.+?)\)\s*\{([^}]*)\}")
    _FOR_RE = re.compile(r"for\s*\((.+?)\)\s*\{([^}]*)\}")
    _FUNC_RE = re.compile(r"function\s+(\w+)\s*\(([^)]*)\)\s*\{([^}]*)\}")
    _RETURN_RE = re.compile(r"return\s+(.+?)\s*;")
    _STR_RE = re.compile(r"^[\"\'](.*?)[\"\']$")
    _NUM_RE = re.compile(r"^-?\d+\.?\d*$")

    def __init__(self):
        self.scope = JSScope()
        self.output: List[str] = []
        self._max_iterations = 10000

    def eval_expr(self, expr):
        expr = expr.strip()
        if not expr:
            return JSValue.undefined()
        if expr == "true":
            return JSValue.boolean(True)
        if expr == "false":
            return JSValue.boolean(False)
        if expr == "null":
            return JSValue.null()
        if expr == "undefined":
            return JSValue.undefined()
        m = self._STR_RE.match(expr)
        if m:
            return JSValue.string(m.group(1))
        if self._NUM_RE.match(expr):
            n = float(expr)
            if n == int(n):
                n = int(n)
            return JSValue.number(n)
        if expr.startswith("[") and expr.endswith("]"):
            inner = expr[1:-1].strip()
            if not inner:
                return JSValue.array([])
            items = [self.eval_expr(i.strip()) for i in self._split_args(inner)]
            return JSValue.array(items)
        if expr.startswith("{") and expr.endswith("}"):
            return JSValue.object({})
        for op in ["===", "!==", "==", "!=", "<=", ">=", "<", ">",
                    "+", "-", "*", "/", "%", "&&", "||"]:
            parts = self._split_binary(expr, op)
            if parts:
                left = self.eval_expr(parts[0])
                right = self.eval_expr(parts[1])
                return self._binary_op(left, op, right)
        if expr.startswith("!"):
            val = self.eval_expr(expr[1:])
            return JSValue.boolean(not val.to_bool())
        m = self._CALL_RE.match(expr)
        if m:
            return self._call_function(m.group(1), m.group(2))
        if "." in expr:
            return self._resolve_dotted(expr)
        return self.scope.get(expr)

    def _split_binary(self, expr, op):
        depth = 0
        i = 0
        while i < len(expr):
            c = expr[i]
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
            elif depth == 0 and expr[i:i+len(op)] == op:
                left = expr[:i].strip()
                right = expr[i+len(op):].strip()
                if left and right:
                    return (left, right)
            i += 1
        return None

    def _binary_op(self, left, op, right):
        lv = left.to_python()
        rv = right.to_python()
        if op == "+":
            if left.type == "string" or right.type == "string":
                return JSValue.string(str(lv) + str(rv))
            return JSValue.number((lv or 0) + (rv or 0))
        if op == "-": return JSValue.number((lv or 0) - (rv or 0))
        if op == "*": return JSValue.number((lv or 0) * (rv or 0))
        if op == "/": return JSValue.number((lv or 0) / (rv or 1))
        if op == "%": return JSValue.number((lv or 0) % (rv or 1))
        if op in ("==", "==="): return JSValue.boolean(lv == rv)
        if op in ("!=", "!=="): return JSValue.boolean(lv != rv)
        if op == "<": return JSValue.boolean(lv < rv)
        if op == ">": return JSValue.boolean(lv > rv)
        if op == "<=": return JSValue.boolean(lv <= rv)
        if op == ">=": return JSValue.boolean(lv >= rv)
        if op == "&&": return right if left.to_bool() else left
        if op == "||": return left if left.to_bool() else right
        return JSValue.undefined()

    def _resolve_dotted(self, expr):
        parts = expr.split(".")
        val = self.scope.get(parts[0])
        for part in parts[1:]:
            if val.type == "object" and isinstance(val.value, dict):
                v = val.value.get(part)
                if v is None:
                    return JSValue.undefined()
                if isinstance(v, JSValue):
                    val = v
                else:
                    val = JSValue(v, "number" if isinstance(v, (int, float)) else "string")
            else:
                return JSValue.undefined()
        return val

    def _call_function(self, name, args_str):
        args = [self.eval_expr(a) for a in self._split_args(args_str)] if args_str.strip() else []
        parts = name.split(".")
        if len(parts) == 1:
            fn = self.scope.get(name)
            if fn.type == "function":
                return fn.value(args)
            return JSValue.undefined()
        obj = self.scope.get(parts[0])
        for part in parts[1:-1]:
            if obj.type == "object" and isinstance(obj.value, dict):
                obj = obj.value.get(part)
                if isinstance(obj, dict):
                    obj = JSValue.object(obj)
                elif not isinstance(obj, JSValue):
                    return JSValue.undefined()
            else:
                return JSValue.undefined()
        method_name = parts[-1]
        target = obj.value if isinstance(obj, JSValue) else obj
        if isinstance(target, dict) and method_name in target:
            fn = target[method_name]
            if callable(fn):
                return fn(args)
            return JSValue(fn)
        return JSValue.undefined()

    def _split_args(self, s):
        args = []
        depth = 0
        current = ""
        for c in s:
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
            elif c == "," and depth == 0:
                args.append(current.strip())
                current = ""
                continue
            current += c
        if current.strip():
            args.append(current.strip())
        return args

    def execute(self, code):
        lines = self._preprocess(code)
        for line in lines:
            self._exec_line(line)

    def _preprocess(self, code):
        code = re.sub(r"//.*$", "", code, flags=re.MULTILINE)
        code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
        lines = []
        for line in code.split("\n"):
            line = line.strip()
            if line:
                lines.append(line)
        return lines

    def _exec_line(self, line):
        m = self._FUNC_RE.match(line)
        if m:
            name, params, body = m.group(1), m.group(2), m.group(3)
            param_names = [p.strip() for p in params.split(",") if p.strip()]
            def make_fn(pnames, fbody):
                def fn(args):
                    child = JSScope(self.scope)
                    for i, pn in enumerate(pnames):
                        child.declare(pn, args[i] if i < len(args) else JSValue.undefined())
                    old = self.scope
                    self.scope = child
                    result = JSValue.undefined()
                    for fl in fbody.split(";"):
                        fl = fl.strip()
                        if not fl:
                            continue
                        rm = self._RETURN_RE.match(fl)
                        if rm:
                            result = self.eval_expr(rm.group(1))
                            break
                        self._exec_line(fl + ";")
                    self.scope = old
                    return result
                return fn
            self.scope.declare(name, JSValue.function(make_fn(param_names, body)))
            return
        m = self._VAR_RE.match(line)
        if m:
            name, expr = m.group(1), m.group(2)
            self.scope.declare(name, self.eval_expr(expr))
            return
        m = self._ASSIGN_RE.match(line)
        if m:
            name, expr = m.group(1), m.group(2)
            self.scope.set(name, self.eval_expr(expr))
            return
        m = self._IF_RE.match(line)
        if m:
            cond = self.eval_expr(m.group(1))
            if cond.to_bool():
                for sl in m.group(2).split(";"):
                    sl = sl.strip()
                    if sl:
                        self._exec_line(sl + ";")
            return
        m = self._CALL_RE.match(line)
        if m:
            self._call_function(m.group(1), m.group(2))
            return

    @property
    def stats(self):
        return {
            "variables": len(self.scope.variables),
            "output": list(self.output),
        }


class JSEngine:
    """Full JS engine with DOM bindings for BridBrowser."""
    def __init__(self, document=None):
        self.runtime = JSRuntime()
        self.dom = DOMBinding(document)
        self.dom.bind(self.runtime.scope)

    def execute(self, code):
        self.runtime.execute(code)

    def eval(self, expr):
        return self.runtime.eval_expr(expr)

    @property
    def console_output(self):
        return self.dom.console_log

    @property
    def alerts(self):
        return self.dom.alerts

    @property
    def stats(self):
        return {
            "runtime": self.runtime.stats,
            "console": self.dom.console_log,
            "alerts": self.dom.alerts,
            "timers": len(self.dom.timers),
        }
