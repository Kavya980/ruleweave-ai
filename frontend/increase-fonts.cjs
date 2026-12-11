
const fs = require("fs");

const file = "src/index.css";

let css = fs.readFileSync(file, "utf8");

// Increase all font-size declarations by 20%
css = css.replace(
  /(font-size\s*:\s*)(\d*\.?\d+)px/gi,
  (_, prefix, size) => prefix + (Number(size) * 1.2).toFixed(1) + "px"
);

// Increase pixel font sizes inside font shorthand declarations
css = css.replace(
  /(font\s*:\s*[^;{}]*?\s)(\d*\.?\d+)px/gi,
  (_, prefix, size) => prefix + (Number(size) * 1.2).toFixed(1) + "px"
);

// Remove the accidental 10px root font size
css = css.replace(/html\s*\{\s*font-size\s*:\s*10px\s*;?\s*\}/gi, "");

fs.writeFileSync(file, css, "utf8");

console.log("All CSS font sizes increased by 20%!");
