// Tokenize Japanese lines with kuromoji.js (IPADIC), marking unknown words. Used by tools/re/kanji_check.py.
//   node tools/re/jptok.js KUROMOJI_DIR < lines.txt > tokens.txt
// KUROMOJI_DIR = a clone of github.com/takuyaa/kuromoji.js (its build/kuromoji.js + dict/ are committed there).
// Output, one line per input line: tokens joined by "|", unknown words suffixed with "?".
const fs = require("fs");
const dir = process.argv[2];

// build/kuromoji.js is the browser bundle: give it an XMLHttpRequest that reads local files.
global.XMLHttpRequest = class {
  open(method, url) { this.url = url; }
  send() {
    const buf = fs.readFileSync(this.url);
    this.status = 200;
    this.response = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    this.onload && this.onload();
  }
};
const kuromoji = require(dir + "/build/kuromoji.js");
kuromoji.builder({ dicPath: dir + "/dict/" }).build((err, tok) => {
  if (err) throw err;
  const lines = fs.readFileSync(0, "utf8").split("\n");
  const out = lines.map(s => s ? tok.tokenize(s).map(x => x.surface_form + (x.word_type === "UNKNOWN" ? "?" : "")).join("|") : "");
  process.stdout.write(out.join("\n"));
});
