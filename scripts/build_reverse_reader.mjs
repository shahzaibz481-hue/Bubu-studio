/* Builds docs/reverse/vendor/tf/transformers.min.js: transformers.js with only the two models the studio uses
   (CLIP and Florence-2) in its model list. Run in a folder with:
   npm i @huggingface/transformers@4.3.2 esbuild && node <repo>/scripts/build_reverse_reader.mjs <output file> */
import fs from "fs";import path from "path";import{createRequire}from"module";
const need=createRequire(path.join(process.cwd(),"x.js")),esbuild=need("esbuild"),KEEP=/^\s*\["(clip|florence2)", /;
await esbuild.build({stdin:{contents:'export {env,CLIPVisionModelWithProjection,AutoProcessor,Florence2ForConditionalGeneration,RawImage} from "@huggingface/transformers";',resolveDir:process.cwd()},bundle:true,format:"esm",minify:true,platform:"browser",legalComments:"eof",outfile:process.argv[2],
  plugins:[{name:"only-used-models",setup(b){b.onLoad({filter:/transformers\.web\.js$/},a=>({loader:"js",contents:fs.readFileSync(a.path,"utf8").split("\n").filter(l=>!/^\s*\["[a-z0-9_.-]+", "[A-Za-z0-9]+"\],?$/.test(l)||KEEP.test(l)).filter(l=>{const m=/^\s*(\w+): \(\) => (\w+),?$/.exec(l);return!m||m[1]!==m[2]||!/(Model|For[A-Z]\w+)$/.test(m[1])||/^(CLIP|Florence2|Auto|PreTrainedModel)/.test(m[1])}).join("\n")}))}}]});
