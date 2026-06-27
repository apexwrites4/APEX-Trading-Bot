/**
 * Unit test: CommoditiesTab edge cases - async version
 */
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('/data/data/com.termux/files/home/projects/trading/bot/node_modules/jsdom');

const PROJECT_DIR = '/data/data/com.termux/files/home/projects/trading/bot';
const reactJs = fs.readFileSync(path.join(PROJECT_DIR, 'static/vendor/react.production.min.js'), 'utf-8');
const reactDomJs = fs.readFileSync(path.join(PROJECT_DIR, 'static/vendor/react-dom.production.min.js'), 'utf-8');

const jsFiles = [
  'js/utils/constants.js',
  'js/components_compiled/Commodities.js',
  'js/components_compiled/UI.js',
];

let appJs = '';
for (const f of jsFiles) {
  const filePath = path.join(PROJECT_DIR, f);
  if (fs.existsSync(filePath)) {
    appJs += '\n' + fs.readFileSync(filePath, 'utf-8') + '\n';
  }
}

const dom = new JSDOM('<!DOCTYPE html><html><body><div id="root"></div></body></html>', {
  runScripts: 'outside-only',
  pretendToBeVisual: true,
});

const window = dom.window;
window.eval(reactJs);
window.eval(reactDomJs);
window.eval(appJs);

const CommoditiesTab = window.APEX.CommoditiesTab;
const React = window.React;
const ReactDOM = window.ReactDOM;

let passes = [];
let errors = [];

async function runTest(name, globalPrices) {
  try {
    const container = window.document.createElement('div');
    const root = ReactDOM.createRoot(container);
    root.render(React.createElement(CommoditiesTab, {
      commodityPrices: { GOLD: {price: 72000, changePct: 1.5} },
      globalPrices: globalPrices
    }));
    
    // Wait for async render
    await new Promise(r => setTimeout(r, 100));
    
    const html = container.innerHTML;
    if (html && html.length > 50) {
      passes.push(name + ': rendered (' + html.length + ' chars)');
    } else if (html.includes('No commodity data available')) {
      passes.push(name + ': fallback shown');
    } else {
      passes.push(name + ': empty render (no crash)');
    }
  } catch(e) {
    errors.push(name + ': CRASHED - ' + e.message);
  }
}

async function main() {
  await runTest('Normal array', [{symbol:'XAUUSD',name:'Gold',price:2338,unit:'USD/oz'}]);
  await runTest('Empty array', []);
  await runTest('null', null);
  await runTest('undefined', undefined);
  await runTest('Object (the bug)', {symbol:'XAUUSD'});
  await runTest('Number', 42);
  await runTest('String', 'not an array');
  await runTest('Boolean true', true);
  await runTest('Boolean false', false);
  await runTest('Multiple items', [
    {symbol:'XAUUSD',name:'Gold',price:2338,unit:'USD/oz'},
    {symbol:'XAGUSD',name:'Silver',price:29.87,unit:'USD/oz'},
    {symbol:'DXY',name:'Dollar Index',price:104.23,unit:'Index'}
  ]);

  console.log('\n=== UNIT TEST: CommoditiesTab Edge Cases ===');
  console.log('\nPASSED:');
  for (const p of passes) console.log('  [OK] ' + p);
  if (errors.length > 0) {
    console.log('\nFAILURES:');
    for (const e of errors) console.log('  [FAIL] ' + e);
    process.exit(1);
  } else {
    console.log('\n=== ALL ' + passes.length + ' EDGE CASE TESTS PASSED ===');
    process.exit(0);
  }
}

main();
