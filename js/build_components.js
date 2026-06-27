#!/usr/bin/env node
const babel = require('/data/data/com.termux/files/home/projects/trading/bot/static/vendor/babel.min.js');
const fs = require('fs');
const path = require('path');

const componentsDir = '/data/data/com.termux/files/home/projects/trading/bot/js/components';
const outDir = '/data/data/com.termux/files/home/projects/trading/bot/js/components_compiled';

if (!fs.existsSync(outDir)) fs.mkdirSync(outDir);

const files = fs.readdirSync(componentsDir).filter(f => f.endsWith('.jsx'));
console.log('Transpiling JSX files:', files.length);

for (const fname of files) {
    const src = path.join(componentsDir, fname);
    const code = fs.readFileSync(src, 'utf8');
    
    // Remove import statements
    const lines = code.split('\n').filter(l => !l.trim().startsWith('import '));
    const cleanCode = lines.join('\n');
    
    try {
        const result = babel.transform(cleanCode, {
            presets: [['react', { runtime: 'automatic' }]],
            filename: fname
        });
        
        // The result uses automatic JSX runtime with ES module imports
        // We need to convert this to use global React.createElement instead
        let output = result.code;
        
        // Remove ES module import lines from react/jsx-runtime
        output = output.replace(/import\s*\{[^}]*\}\s*from\s*["']react\/jsx-runtime["'];?\n?/g, '');
        output = output.replace(/import\s*\{[^}]*\}\s*from\s*["']react\/jsx-dev-runtime["'];?\n?/g, '');
        
        // Replace _jsx( calls with window.React.createElement(
        // _jsx("div", { className: "x" }, "child") -> window.React.createElement("div", { className: "x" }, "child")
        output = output.replace(/_jsx\(/g, 'window.React.createElement(');
        output = output.replace(/_jsxs\(/g, 'window.React.createElement(');
        output = output.replace(/_jsxDEV\(/g, 'window.React.createElement(');
        
        const outFile = path.join(outDir, fname.replace('.jsx', '.js'));
        fs.writeFileSync(outFile, output);
        console.log('  OK ' + fname + ' -> ' + path.basename(outFile));
    } catch(e) {
        console.log('  FAIL ' + fname + ': ' + e.message.split('\n')[0]);
    }
}

console.log('\nDone.');
