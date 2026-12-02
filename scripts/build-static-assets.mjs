// SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
// SPDX-License-Identifier: AGPL-3.0-only
import { readdir, readFile, unlink, writeFile } from "node:fs/promises";
import { basename } from "node:path";
import { fileURLToPath } from "node:url";
import { minify } from "terser";

const assetRoot = new URL("../insight_ui/static/insight_ui/", import.meta.url);
const checkMode = process.argv.includes("--check");

const assetGroups = [
    {
        directory: new URL("js/", assetRoot),
        extension: ".js",
        minExtension: ".min.js",
        build: minifyJavaScript,
        label: "JavaScript",
    },
    {
        directory: new URL("css/", assetRoot),
        extension: ".css",
        minExtension: ".min.css",
        build: minifyCss,
        label: "CSS",
    },
];

function toMinifiedName(sourceFile, extension, minExtension) {
    return sourceFile.slice(0, -extension.length) + minExtension;
}

function toMinifiedJavaScriptSpecifier(specifier) {
    if (!specifier.startsWith("./") && !specifier.startsWith("../")) {
        return specifier;
    }
    if (!specifier.endsWith(".js") || specifier.endsWith(".min.js")) {
        return specifier;
    }

    return specifier.slice(0, -".js".length) + ".min.js";
}

function rewriteJavaScriptModuleSpecifiers(sourceFile, code) {
    const rewriteStaticSpecifier = (_match, prefix, quote, specifier) => {
        const rewrittenSpecifier = toMinifiedJavaScriptSpecifier(specifier);
        return `${prefix}${quote}${rewrittenSpecifier}${quote}`;
    };
    const rewriteDynamicSpecifier = (_match, prefix, quote, specifier, suffix) => {
        const rewrittenSpecifier = toMinifiedJavaScriptSpecifier(specifier);
        return `${prefix}${quote}${rewrittenSpecifier}${quote}${suffix}`;
    };

    const rewritten = code
        .replace(/\b(from\s*)(["'])([^"']+)\2/g, rewriteStaticSpecifier)
        .replace(/\b(import\s*)(["'])([^"']+)\2/g, rewriteStaticSpecifier)
        .replace(/\b(import\s*\(\s*)(["'])([^"']+)\2(\s*\))/g, rewriteDynamicSpecifier);

    const remainingUnminifiedImports = [
        ...rewritten.matchAll(/\b(?:from\s*|import\s*|import\s*\(\s*)(["'])(\.{1,2}\/[^"']+\.js)\1/g),
    ].filter((match) => !match[2].endsWith(".min.js"));

    if (remainingUnminifiedImports.length > 0) {
        const specifiers = remainingUnminifiedImports.map((match) => match[2]).join(", ");
        throw new Error(`Unminified relative module imports remain in ${sourceFile}: ${specifiers}`);
    }

    return rewritten;
}

async function minifyJavaScript(sourceFile, source) {
    const isModule = /\b(?:import|export)\b/.test(source);
    const result = await minify({ [sourceFile]: source }, {
        module: isModule,
        ecma: 2022,
        compress: true,
        mangle: true,
        format: { comments: false },
    });

    if (!result.code) {
        throw new Error(`Terser produced empty output for ${sourceFile}`);
    }

    return isModule ? rewriteJavaScriptModuleSpecifiers(sourceFile, result.code) : result.code;
}

async function minifyCss(sourceFile, source) {
    const minified = source
        .replace(/\/\*[\s\S]*?\*\//g, (comment) => comment.startsWith("/*!") ? comment : "")
        .replace(/\s+/g, " ")
        .replace(/\s*([{};,])\s*/g, "$1")
        .replace(/:\s+/g, ":")
        .replace(/;}/g, "}")
        .trim();

    if (!minified) {
        throw new Error(`CSS minifier produced empty output for ${sourceFile}`);
    }

    validateCssOutput(sourceFile, source, minified);

    return minified;
}

function validateCssOutput(sourceFile, source, output) {
    const missingLicenseComments = [...source.matchAll(/\/\*![\s\S]*?\*\//g)]
        .map((match) => match[0].replace(/\s+/g, " ").trim())
        .filter((comment) => !output.includes(comment));

    if (missingLicenseComments.length > 0) {
        throw new Error(`Minified ${sourceFile} is missing required license comments`);
    }

    if (sourceFile !== "tailwind.css") {
        return;
    }

    const semanticColors = ["primary", "secondary", "success", "warning", "danger", "info"];
    const colorFamilies = [
        ["bg", "background-color", semanticColors],
        ["fill", "fill", semanticColors],
        ["text", "color", semanticColors],
    ];
    // Icon colors (IconConfig.color_class): family -text tokens, text roles as shorthand, the link color in long form.
    const iconColors = [
        ...semanticColors.map((color) => [`text-insight-${color}-text`, `${color}-text`]),
        ...["headline", "body", "muted"].map((role) => [`text-insight-${role}`, `text-${role}`]),
        ["text-insight-text-link", "text-link"],
    ];
    const requiredPatterns = [
        ...colorFamilies.flatMap(([prefix, property, colors]) => colors.map((color) => [
            `.${prefix}-insight-${color}`,
            new RegExp(`\\.${prefix}-insight-${color}\\{[^}]*${property}:\\s*var\\(--color-insight-${color}\\)`),
        ])),
        ...iconColors.map(([className, token]) => [
            `.${className}`,
            new RegExp(`\\.${className}\\{[^}]*color:\\s*var\\(--color-insight-${token}\\)`),
        ]),
        [".btn-primary", /\.btn-primary[,{]/],
        [".btn-light", /\.btn-light[,{]/],
        [".btn-outline", /\.btn-outline\{/],
        [".lg:flex-row", /\.lg\\:flex-row\{/],
        [".lg:hidden", /\.lg\\:hidden\{/],
        [".xl:block", /\.xl\\:block\{/],
    ];
    const missingTokens = requiredPatterns.filter(([, pattern]) => !pattern.test(output)).map(([label]) => label);

    if (missingTokens.length > 0) {
        throw new Error(`Minified ${sourceFile} is missing required selectors: ${missingTokens.join(", ")}`);
    }
}

async function processAssetGroup({ directory, extension, minExtension, build, label }) {
    const entries = await readdir(directory, { withFileTypes: true });
    const sourceFiles = entries
        .filter((entry) => entry.isFile())
        .map((entry) => entry.name)
        .filter((name) => name.endsWith(extension) && !name.endsWith(minExtension))
        .sort();

    if (sourceFiles.length === 0) {
        throw new Error(`No ${label} source files found in ${fileURLToPath(directory)}`);
    }

    const generatedFiles = new Set();
    const staleFiles = [];

    for (const sourceFile of sourceFiles) {
        const sourceUrl = new URL(sourceFile, directory);
        const source = await readFile(sourceUrl, "utf8");
        const outputFile = toMinifiedName(sourceFile, extension, minExtension);
        const outputUrl = new URL(outputFile, directory);
        const minified = await build(sourceFile, source);
        const output = [
            `/* Generated from ${sourceFile}; do not edit directly. Run npm run build:js. */`,
            minified,
            "",
        ].join("\n");

        if (checkMode) {
            try {
                const existingOutput = await readFile(outputUrl, "utf8");
                if (existingOutput !== output) {
                    staleFiles.push(outputFile);
                }
            } catch (error) {
                if (error.code !== "ENOENT") {
                    throw error;
                }
                staleFiles.push(outputFile);
            }
        } else {
            await writeFile(outputUrl, output, "utf8");
        }

        generatedFiles.add(outputFile);

        const sourceBytes = Buffer.byteLength(source, "utf8");
        const outputBytes = Buffer.byteLength(output, "utf8");
        const ratio = Math.round((outputBytes / sourceBytes) * 100);
        console.log(`${basename(sourceFile)} -> ${outputFile} (${outputBytes}/${sourceBytes} bytes, ${ratio}%)`);
    }

    for (const entry of entries) {
        if (entry.isFile() && entry.name.endsWith(minExtension) && !generatedFiles.has(entry.name)) {
            if (checkMode) {
                staleFiles.push(entry.name);
            } else {
                await unlink(new URL(entry.name, directory));
                console.log(`Removed stale generated file ${entry.name}`);
            }
        }
    }

    return staleFiles;
}

const staleFiles = [];
for (const group of assetGroups) {
    staleFiles.push(...await processAssetGroup(group));
}

if (staleFiles.length > 0) {
    console.error(`Generated static assets are stale: ${staleFiles.join(", ")}`);
    console.error("Run npm run build:js to regenerate the local CDN build artifacts.");
    process.exit(1);
}

if (checkMode) {
    console.log("generated static assets are current");
}
