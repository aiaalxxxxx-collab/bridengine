"""BridEngine Web — CSS style resolver (Dungeon 7 patch)."""


class StyleRule:
    def __init__(self, selector, properties, specificity=0):
        self.selector = selector
        self.properties = properties or {}
        self.specificity = specificity


class StyleResolver:
    """Resolves CSS styles for DOM nodes using specificity cascade."""

    def __init__(self, rules=None):
        self.rules = rules or []

    def add_rule(self, selector, properties, specificity=0):
        self.rules.append(StyleRule(selector, properties, specificity))

    def resolve(self, node_tag, node_classes=None, node_id=None):
        matched = {}
        node_classes = node_classes or []
        applicable = []
        for rule in self.rules:
            sel = rule.selector
            if sel == node_tag:
                applicable.append(rule)
            elif sel.startswith(".") and sel[1:] in node_classes:
                applicable.append(rule)
            elif sel.startswith("#") and sel[1:] == node_id:
                applicable.append(rule)
        applicable.sort(key=lambda r: r.specificity)
        for rule in applicable:
            matched.update(rule.properties)
        return matched


class LayoutEngine:
    """Basic block/inline layout."""

    def __init__(self, viewport_w=800, viewport_h=600):
        self.vw = viewport_w
        self.vh = viewport_h

    def layout(self, nodes):
        y = 0
        result = []
        for node in nodes:
            h = node.get("height", 20)
            result.append({"x": 0, "y": y, "w": self.vw, "h": h, "node": node})
            y += h
        return result
