"""DUNGEON 7: WEB ENGINE вЂ” Test Suite (50+ tests).
Tests for all 5 bosses: HTMLParser, CSSParser, Layout, JSEngine, WebRenderer
"""
import sys, os, time

# Add parent dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

passed = 0
failed = 0
errors = []

def test(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print(f"  вњ… {name}")
    else:
        failed += 1
        errors.append(name)
        print(f"  вќЊ {name}")

t0 = time.time()

# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
# BOSS 29: HTML PARSER
# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
print("\nвљ”пёЏ  BOSS 29: HTML PARSER")
print("=" * 50)
from engine.web.htmlparser import HTMLParser, HTMLTokenizer, Document, DOMNode, NodeType

parser = HTMLParser()

# Test 1-3: Basic parsing
doc = parser.parse("<html><body><p>Hello</p></body></html>")
test("Basic HTML parse", doc is not None)
test("Document type", isinstance(doc, Document))
test("Body exists", doc.body is not None)

# Test 4-6: Element attributes
doc = parser.parse('<div id="app" class="main container"><p>Text</p></div>')
app = doc.query_selector("#app")
test("getElementById", app is not None)
test("Class list", "main" in app.class_list and "container" in app.class_list)
test("Inner text", app.inner_text.strip() == "Text")

# Test 7-9: Nested elements
doc = parser.parse("<ul><li>One</li><li>Two</li><li>Three</li></ul>")
items = doc.query_selector_all("li")
test("Nested list items", len(items) == 3)
test("First item text", items[0].inner_text.strip() == "One")
test("Last item text", items[2].inner_text.strip() == "Three")

# Test 10-12: Self-closing & void elements
doc = parser.parse('<img src="test.png"><br><hr><input type="text">')
imgs = doc.query_selector_all("img")
test("Void element img", len(imgs) == 1)
test("Img src attribute", imgs[0].get_attribute("src") == "test.png")
brs = doc.query_selector_all("br")
test("Void element br", len(brs) >= 1)

# Test 13-15: Complex document
html = """<!DOCTYPE html>
<html>
<head><title>Test Page</title></head>
<body>
  <header><nav><a href="/">Home</a></nav></header>
  <main><article><h1>Title</h1><p>Content here</p></article></main>
  <footer><p>Copyright 2026</p></footer>
</body></html>"""
doc = parser.parse(html)
test("DOCTYPE parsed", doc.doctype is not None)
test("Title text", doc.title == "Test Page")
test("Links found", len(doc.links) >= 1)

# Test 16: HTML entities
doc = parser.parse("<p>&amp; &lt; &gt; &quot;</p>")
text = doc.query_selector("p").inner_text
test("HTML entities decoded", "&" in text and "<" in text)

# Test 17: Serialization roundtrip
doc = parser.parse("<div><p>Hello</p></div>")
html_out = doc.serialize()
test("Serialize output", "<div>" in html_out and "<p>" in html_out)


# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
# BOSS 30: CSS PARSER
# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
print("\nвљ”пёЏ  BOSS 30: CSS PARSER")
print("=" * 50)
from engine.web.cssparser import CSSParser, CSSRule, Selector, StyleResolver, Specificity

css_parser = CSSParser()

# Test 18-20: Basic rules
rules = css_parser.parse("body { margin: 0; padding: 0; }")
test("Parse CSS rule", len(rules) >= 1)
test("Rule selector", rules[0].selectors[0].raw == "body")
test("Rule properties", "margin" in rules[0].declarations)

# Test 21-23: Multiple selectors
rules = css_parser.parse("h1, h2, h3 { color: red; font-weight: bold; }")
test("Multiple selectors", len(rules[0].selectors) >= 2)
test("Color property", rules[0].declarations.get("color") == "red")
test("Font weight", rules[0].declarations.get("font-weight") == "bold")

# Test 24-26: Specificity
s1 = Selector("div")
s2 = Selector("#main")
s3 = Selector(".container")
test("Tag specificity", s1.specificity.c > 0)
test("ID specificity > class", s2.specificity.b > s3.specificity.b)
test("Specificity comparison", s2.specificity > s1.specificity)

# Test 27-28: Complex selectors
rules = css_parser.parse("div.main > p.text { font-size: 14px; line-height: 1.5; }")
test("Complex selector parse", len(rules) >= 1)
test("Font size value", "14px" in rules[0].declarations.get("font-size", ""))

# Test 29: Style resolver
rules = css_parser.parse("p { color: blue; } .red { color: red; }")
resolver = StyleResolver(rules)
doc = HTMLParser().parse('<p class="red">Text</p>')
p = doc.query_selector("p")
style_tree = resolver.resolve(p)
test("Style resolution", style_tree["style"].get("color") == "red")

# Test 30: Shorthand expansion
rules = css_parser.parse("div { margin: 10px 20px; padding: 5px; }")
decls = rules[0].declarations
test("Shorthand margin", "margin-top" in decls or "margin" in decls)


# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
# BOSS 31: LAYOUT ENGINE
# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
print("\nвљ”пёЏ  BOSS 31: LAYOUT ENGINE")
print("=" * 50)
from engine.web.layout import (LayoutEngine, LayoutBox, LayoutTree, BoxModel,
                     Rect, EdgeSizes, DisplayType, PositionType)

# Test 31-33: Box model
bm = BoxModel()
bm.content = Rect(10, 10, 200, 100)
bm.padding = EdgeSizes(5, 5, 5, 5)
bm.border = EdgeSizes(1, 1, 1, 1)
bm.margin = EdgeSizes(10, 10, 10, 10)
test("Content rect", bm.content.width == 200)
pb = bm.padding_box
test("Padding box", pb.width == 210 and pb.height == 110)
test("Total width", bm.total_width == 232)

# Test 34-36: Layout box
box = LayoutBox(display=DisplayType.BLOCK)
box.box.content.width = 300
box.box.content.height = 200
test("Block display", box.is_block)
test("Not inline", not box.is_inline)
inline = LayoutBox(display=DisplayType.INLINE)
test("Inline display", inline.is_inline)

# Test 37-38: Layout engine
engine = LayoutEngine(1280, 720)
root = LayoutBox(display=DisplayType.BLOCK)
root.style = {"width": "800px"};
child1 = LayoutBox(display=DisplayType.BLOCK)
child1.style = {"height": "100px"}
child2 = LayoutBox(display=DisplayType.BLOCK)
child2.style = {"height": "200px"}
root.add_child(child1)
root.add_child(child2)
engine.layout(root)
test("Block layout stacks vertically", child2.box.content.y >= 100)
test("Root width from style", root.box.content.width == 800)

# Test 39-40: Flex layout
flex = LayoutBox(display=DisplayType.FLEX)
flex.style = {"flex-direction": "row", "width": "600px"}
flex.box.content.width = 600
fc1 = LayoutBox(display=DisplayType.BLOCK)
fc1.style = {"width": "200px", "height": "50px"}
fc2 = LayoutBox(display=DisplayType.BLOCK)
fc2.style = {"width": "200px", "height": "50px"}
flex.add_child(fc1); flex.add_child(fc2)
engine.layout(flex)
test("Flex row layout", fc2.box.content.x >= 200)
test("Flex child height", fc1.box.content.height == 50)

# Test 41: Hit test
lt = LayoutTree(800, 600)
lt.root = root
hit = lt.hit_test(400, 150)
test("Hit test finds box", hit is not None)

# Test 42: Collect all boxes
boxes = lt.collect_boxes()
test("Collect boxes", len(boxes) >= 3)


# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
# BOSS 32: JS ENGINE
# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
print("\nвљ”пёЏ  BOSS 32: JS ENGINE")
print("=" * 50)
from engine.web.jsengine import JSValue, JSScope, JSRuntime, DOMBinding, JSEngine

# Test 43-45: JSValue types
test("JSValue number", JSValue.number(42).to_python() == 42)
test("JSValue string", JSValue.string("hi").to_python() == "hi")
test("JSValue boolean", JSValue.boolean(True).to_bool() == True)

# Test 46-47: JSValue truthiness
test("Undefined is falsy", not JSValue.undefined().to_bool())
test("Non-empty string truthy", JSValue.string("x").to_bool())

# Test 48: JSScope
scope = JSScope()
scope.declare("x", JSValue.number(10))
test("Scope get", scope.get("x").to_python() == 10)

# Test 49: Child scope
child = JSScope(scope)
child.declare("y", JSValue.number(20))
test("Child scope inherits", child.get("x").to_python() == 10)

# Test 50-52: JSRuntime execution
rt = JSRuntime()
logs = []
rt.scope.declare("console", JSValue.object({
    "log": lambda a: logs.append(" ".join(str(x.to_python()) for x in a))}))
rt.execute('var x = 10;\nvar y = 20;\nvar sum = x + y;\nconsole.log(sum);')
test("JS var declaration", rt.scope.get("x").to_python() == 10)
test("JS arithmetic", rt.scope.get("sum").to_python() == 30)
test("JS console.log", "30" in logs)

# Test 53-54: String operations
rt2 = JSRuntime()
rt2.execute('var name = "Brid";\nvar full = name + "Browser";')
test("JS string var", rt2.scope.get("name").to_python() == "Brid")
test("JS string concat", rt2.scope.get("full").to_python() == "BridBrowser")

# Test 55-56: Comparisons
rt3 = JSRuntime()
rt3.execute('var a = 5;\nvar b = 10;\nvar lt = a < b;\nvar gt = a > b;')
test("JS less than", rt3.scope.get("lt").to_python() == True)
test("JS greater than", rt3.scope.get("gt").to_python() == False)

# Test 57: Boolean eval
rt4 = JSRuntime()
rt4.execute('var t = true;\nvar f = false;\nvar neg = !t;')
test("JS boolean negation", rt4.scope.get("neg").to_python() == False)


# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
# BOSS 33: WEB RENDERER
# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
print("\nвљ”пёЏ  BOSS 33: WEB RENDERER")
print("=" * 50)
from engine.web.webrenderer import (Color, PaintCommand, PaintType, TextRenderer,
                          DisplayList, RenderTreeBuilder, LayerCompositor,
                          FrameBuffer, WebRenderer)

# Test 58-60: Color
test("Color from name", Color.from_css("red").r == 255)
test("Color from hex", Color.from_css("#00ff00").g == 255)
test("Color transparent", Color.from_css("transparent").a == 0.0)

# Test 61-62: Color operations
c1 = Color(255, 0, 0)
c2 = Color(0, 0, 255)
blend = c1.blend(c2, 0.5)
test("Color blend", 120 <= blend.r <= 130 and 120 <= blend.b <= 130)
test("Color to_hex", c1.to_hex() == "#ff0000")

# Test 63-64: TextRenderer
tw = TextRenderer.measure_text("Hello", 16, "sans-serif")
test("Text measure", 30 <= tw <= 50)
lines = TextRenderer.break_lines("Long text that should wrap around", 50, 16)
test("Text line break", len(lines) >= 2)

# Test 65-67: DisplayList
dl = DisplayList()
dl.add(PaintCommand(type=PaintType.RECT, x=0, y=0, width=100, height=50, z_index=1))
dl.add(PaintCommand(type=PaintType.TEXT, x=10, y=10, width=50, height=20, z_index=2))
test("DisplayList count", dl.count == 2)
dl.sort_by_z_index()
test("DisplayList z-sort", dl.commands[0].z_index < dl.commands[1].z_index)
visible = dl.get_visible(0, 0, 1280, 720)
test("Viewport culling", len(visible) == 2)

# Test 68-69: Hit test
hit = dl.hit_test(20, 15)
test("Hit test finds topmost", hit is not None and hit.type == PaintType.TEXT)
miss = dl.hit_test(500, 500)
test("Hit test miss", miss is None)

# Test 70-72: FrameBuffer
fb = FrameBuffer(100, 100)
test("FB initial white", fb.pixels[0] == (255, 255, 255, 255))
fb.fill_rect(10, 10, 20, 20, Color(255, 0, 0))
test("FB fill rect", fb.pixels[10 * 100 + 10] == (255, 0, 0, 255))
test("FB painted pixels", fb.stats["painted_pixels"] > 0)

# Test 73-74: Alpha blending
fb2 = FrameBuffer(10, 10)
fb2.fill_rect(0, 0, 10, 10, Color(255, 0, 0, 1.0))
fb2.set_pixel(5, 5, Color(0, 0, 255, 0.5), z=1)
px = fb2.pixels[5 * 10 + 5]
test("Alpha blend red+blue", px[0] < 255 and px[2] > 0)
test("Alpha blend produces purple", px[0] > 50 and px[2] > 50)

# Test 75: WebRenderer init
wr = WebRenderer(1280, 720)
test("WebRenderer viewport", wr.viewport_width == 1280)

# Test 76: Scroll
wr.scroll_to(0, 100)
test("Scroll position", wr.scroll_y == 100)

# Test 77: Resize
wr.resize(800, 600)
test("Resize viewport", wr.viewport_width == 800 and wr.viewport_height == 600)


# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
# FINAL REPORT
# в•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђв•ђ
elapsed = time.time() - t0
total = passed + failed
print()
print("=" * 60)
if failed == 0:
    print(f"рџЏ† DUNGEON 7 CLEARED! All {total} tests passed in {elapsed:.2f}s")
    print("   BOSS 29 вљ”пёЏ  HTML Parser  вЂ” DEFEATED")
    print("   BOSS 30 вљ”пёЏ  CSS Parser   вЂ” DEFEATED")
    print("   BOSS 31 вљ”пёЏ  Layout Engine вЂ” DEFEATED")
    print("   BOSS 32 вљ”пёЏ  JS Engine    вЂ” DEFEATED")
    print("   BOSS 33 вљ”пёЏ  Web Renderer вЂ” DEFEATED")
else:
    print(f"рџ’Ђ DUNGEON 7: {passed}/{total} passed, {failed} failed ({elapsed:.2f}s)")
    for e in errors:
        print(f"   вќЊ {e}")
print("=" * 60)
