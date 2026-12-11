// Tests for the Markdown renderer and syntax highlighter in web/index.html.
// Uses only Node.js itself.  Run from the project folder:  node tests/markdown_test.js
"use strict";
const fs = require("fs");
const path = require("path");
const assert = require("assert");

const html = fs.readFileSync(path.join(__dirname, "..", "web", "index.html"), "utf8");
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];
const start = js.indexOf("function esc(s)");
const end = js.indexOf("/* =========================================================================\n   Models");
const {markdown, highlight} = new Function(js.slice(start, end) + "\nreturn {markdown, highlight};")();

let passed = 0;
function test(name, fn){
  try{ fn(); passed++; console.log("PASS " + name); }
  catch(e){ console.log("FAIL " + name + "\n     " + e.message); process.exitCode = 1; }
}
const has = (out, part) => assert.ok(out.includes(part), `expected ${JSON.stringify(part)} in\n     ${out}`);
const lacks = (out, part) => assert.ok(!out.includes(part), `did not expect ${JSON.stringify(part)} in\n     ${out}`);

test("table with alignment and | inside code", () => {
  const out = markdown("| Name | Size |\n|---|---:|\n| a `x|y` | 1 |");
  has(out, "<th>Name</th>"); has(out, 'style="text-align:right"'); has(out, "<code>x|y</code>");
});
test("nested and numbered lists keep their structure", () => {
  const out = markdown("1. one\n2. two\n   - nested\n3. three");
  has(out, "<ol><li>one</li><li>two<ul><li>nested</li></ul></li><li>three</li></ol>");
});
test("code block inside a list loses the list indentation", () => {
  const out = markdown("1. Install:\n   ```bash\n   sudo apt install x\n   ```\n2. Next");
  has(out, '<code><span class="hk">sudo</span>'); has(out, '<ol start="2">');
});
test("unfinished code block while streaming", () => {
  has(markdown("```python\ndef f():"), '<span class="hk">def</span>');
});
test("quotes, rules, headings, task lists", () => {
  const out = markdown("> quoted\n\n---\n\n## Title\n\n- [ ] todo\n- [x] done");
  has(out, "<blockquote><p>quoted</p></blockquote>"); has(out, "<hr>"); has(out, "<h2>Title</h2>");
  has(out, "☐ todo"); has(out, "☑ done");
});
test("bold with italic inside, but no italics from maths", () => {
  const out = markdown("**bold *inner* x** and 2 * 3 * 4 and snake_case_name");
  has(out, "<strong>bold <em>inner</em> x</strong>"); has(out, "2 * 3 * 4"); has(out, "snake_case_name");
});
test("links: brackets and punctuation", () => {
  const out = markdown("See https://example.com/a_(b). And [docs](https://x.org/y?a=1&b=2)");
  has(out, 'href="https://example.com/a_(b)"'); has(out, "</a>."); has(out, 'href="https://x.org/y?a=1&amp;b=2"');
});
test("images are never loaded (privacy)", () => {
  const out = markdown("![cat](https://example.com/cat.png)");
  lacks(out, "<img"); has(out, ">image: cat</a>");
});
test("HTML and javascript: links cannot run", () => {
  const out = markdown('<script>alert(1)</script> <img src=x onerror=alert(1)> [x](javascript:alert(1)) https://a.com/"onmouseover="x');
  lacks(out, "<script"); lacks(out, "<img"); lacks(out, 'href="javascript'); lacks(out, '"onmouseover');
});
test("highlighting: JavaScript", () => {
  const out = highlight("const x = 'a'; // hi\nfoo(0x1F)", "js");
  has(out, '<span class="hk">const</span>'); has(out, '<span class="hc">// hi</span>');
  has(out, '<span class="hf">foo</span>'); has(out, '<span class="hn">0x1F</span>');
});
test("highlighting: shell comments and variables", () => {
  const out = highlight('echo "$HOME" ${#arr} # c', "bash");
  has(out, '<span class="hv">${#arr}</span>'); has(out, '<span class="hc"># c</span>');
});
test("highlighting: unknown language is only escaped", () => {
  assert.strictEqual(highlight("<b>", "brainfuck"), "&lt;b&gt;");
});

console.log(`\n${passed} passed`);
