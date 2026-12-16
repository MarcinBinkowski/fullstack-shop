import { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";
import EditorWorker from "monaco-editor/esm/vs/editor/editor.worker?worker";
import CssWorker from "monaco-editor/esm/vs/language/css/css.worker?worker";
import HtmlWorker from "monaco-editor/esm/vs/language/html/html.worker?worker";
import TsWorker from "monaco-editor/esm/vs/language/typescript/ts.worker?worker";

// Without this the editor loads its code from a public CDN into the admin session.
self.MonacoEnvironment = {
  getWorker(_workerId, label) {
    if (label === "html") return new HtmlWorker();
    if (label === "css") return new CssWorker();
    if (label === "javascript" || label === "typescript") return new TsWorker();
    return new EditorWorker();
  },
};

loader.config({ monaco });
