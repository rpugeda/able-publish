"use strict";
/**
 * BREX / XML layout normalizer (VS Code / Node port of normalize_brex_xml.py).
 * No npm dependencies. Validates tag balance before returning.
 */

class NormalizeError extends Error {
  constructor(message) {
    super(message);
    this.name = "NormalizeError";
  }
}

const TRAIL_INVISIBLE =
  /[ \t\f\v\r\u00a0\u1680\u2000-\u200d\u2028\u2029\u202f\u205f\u3000\ufeff]+$/gm;
const DOCTYPE_RE =
  /<!DOCTYPE\s+(\w+)(\s+[^[\s>][^>]*)?(\s*\[\s*([\s\S]*?)\s*\])?\s*>/i;
const ENTITY_DECL_RE = /<!ENTITY\b[\s\S]*?>/gi;
const OTHER_MARKUPDECL_RE = /<!(?:ELEMENT|ATTLIST|NOTATION)\b[\s\S]*?>/gi;
const PI_OR_COMMENT_OR_CDATA =
  /<!--[\s\S]*?-->|<!\[CDATA\[[\s\S]*?\]\]>|<\?[\s\S]*?\?>/g;
const TAG_RE =
  /<(\/?[A-Za-z_][\w:.-]*)((?:\s+[A-Za-z_][\w:.-]*(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'<>/=]+))?)*\s*)(\/?)>/g;
const ATTR_WS_RE = /\s+/g;
const BETWEEN_TAGS_RE = />\s+</g;

function validateXml(text) {
  let body = text.replace(PI_OR_COMMENT_OR_CDATA, "");
  body = body.replace(DOCTYPE_RE, "");
  const stack = [];
  const tagRe =
    /<(\/?[A-Za-z_][\w:.-]*)((?:\s+[A-Za-z_][\w:.-]*(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'<>/=]+))?)*\s*)(\/?)>/g;
  let m;
  while ((m = tagRe.exec(body)) !== null) {
    const rawName = m[1];
    const selfClose = m[3] === "/";
    if (rawName.startsWith("/")) {
      const name = rawName.slice(1);
      const expect = stack[stack.length - 1];
      if (!stack.length || expect !== name) {
        throw new NormalizeError(
          `XML not well formed: unexpected </${name}> (expected </${expect || "?"}>)`
        );
      }
      stack.pop();
    } else if (!selfClose) {
      stack.push(rawName);
    }
  }
  if (stack.length) {
    throw new NormalizeError(
      `XML not well formed: unclosed <${stack[stack.length - 1]}>`
    );
  }
}

function normalizeDoctype(match, name, ext, subsetGroup, subset) {
  ext = (ext || "").trim();
  const head = `<!DOCTYPE ${name}` + (ext ? ` ${ext}` : "");
  // subsetGroup is the " [ ... ]" group; absent when there is no internal subset.
  if (subsetGroup == null) return head + ">";

  const decls = [];
  let rest = subset || "";
  for (const pattern of [ENTITY_DECL_RE, OTHER_MARKUPDECL_RE]) {
    const found = rest.match(pattern) || [];
    for (const decl of found) {
      decls.push(decl.trim().replace(/\s+/g, " "));
    }
    rest = rest.replace(pattern, " ");
  }
  const leftover = rest.split(/\s+/).filter(Boolean).join(" ");
  if (leftover) decls.push(leftover);
  if (!decls.length) return head + ">";
  return `${head} [\n${decls.join("\n")}\n]>`;
}

function unwrapTag(_match, name, attrs, slash) {
  attrs = (attrs || "").trim();
  if (attrs) attrs = " " + attrs.replace(ATTR_WS_RE, " ").trim();
  if (slash) return `<${name}${attrs}/>`;
  return `<${name}${attrs}>`;
}

function protect(text) {
  const held = [];
  const protectedText = text.replace(PI_OR_COMMENT_OR_CDATA, (m) => {
    held.push(m);
    return `\0PH${held.length - 1}\0`;
  });
  return { protectedText, held };
}

function restore(text, held) {
  return text.replace(/\0PH(\d+)\0/g, (_m, i) => held[Number(i)]);
}

function normalizeText(text) {
  if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
  text = text.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  text = text.replace(TRAIL_INVISIBLE, "");
  text = text.replace(DOCTYPE_RE, normalizeDoctype);

  const { protectedText, held } = protect(text);
  let protected_ = protectedText.replace(TAG_RE, unwrapTag);
  protected_ = protected_.replace(BETWEEN_TAGS_RE, ">\n<");
  protected_ = protected_.replace(/></g, ">\n<");

  const lines = [];
  for (const rawLine of protected_.split("\n")) {
    let line = rawLine.replace(
      /[ \t\f\v\r\u00a0\u1680\u2000-\u200d\u2028\u2029\u202f\u205f\u3000\ufeff]+$/g,
      ""
    );
    const stripped = line.replace(/^[ \t\f\v\u00a0]+/, "");
    if (stripped === "") continue;
    if (stripped.startsWith("<") || stripped.startsWith("\0PH")) {
      lines.push(stripped);
    } else {
      lines.push(line.replace(/[ \t\f\v\u00a0]+$/, ""));
    }
  }
  protected_ = lines.join("\n");
  if (!protected_.endsWith("\n")) protected_ += "\n";

  const out = restore(protected_, held);
  validateXml(out);
  return out;
}

module.exports = {
  NormalizeError,
  normalizeText,
  validateXml,
};
