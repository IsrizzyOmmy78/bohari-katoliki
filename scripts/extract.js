const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");
const html = fs.readFileSync(path.join(root, "bohari_katoliki_wauzaji.html"), "utf8");
const outDir = path.join(root, "scripts", "extracted");
fs.mkdirSync(outDir, { recursive: true });

function slice(startMarker, endMarker) {
  const a = html.indexOf(startMarker);
  if (a < 0) throw new Error("start not found: " + startMarker);
  const b = html.indexOf(endMarker, a);
  if (b < 0) throw new Error("end not found: " + endMarker);
  return html.slice(a, b);
}

// Products + all pushed arrays
const productsCode = slice("const products=[", "function heroGo(d)");
const productsFn = new Function(productsCode + "\nreturn {products};");
const { products } = productsFn();

// Teams + team images
const teamsCode = slice("const TEAMS=", "const REL=");
const teamsFn = new Function(teamsCode + "\nreturn {TEAMS, TIMG};");
const { TEAMS, TIMG } = teamsFn();

// Bundles
const bundlesCode = slice("const B=[", "const P=id=>products.find");
const bundlesFn = new Function(bundlesCode + "\nreturn {B};");
const { B } = bundlesFn();

fs.writeFileSync(path.join(outDir, "products.json"), JSON.stringify(products, null, 0));
fs.writeFileSync(path.join(outDir, "teams.json"), JSON.stringify({ TEAMS, TIMG }, null, 0));
fs.writeFileSync(path.join(outDir, "bundles.json"), JSON.stringify(B, null, 0));

const cats = {};
for (const p of products) cats[p.category] = (cats[p.category] || 0) + 1;
console.log("products:", products.length);
console.log("categories:", JSON.stringify(cats, null, 2));
console.log("teams:", TEAMS.length, "timgs:", TIMG.length, "bundles:", B.length);
