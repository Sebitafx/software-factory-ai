import {defineConfig} from "vite";
import tailwind from "@tailwindcss/vite";
import path from "node:path";
const app = process.env.APP || "inventario";
if (!/^[a-z][a-z0-9-]{0,30}$/.test(app)) throw Error("Aplicación inválida");
export default defineConfig({root:path.resolve("apps",app),plugins:[tailwind()], build:{outDir:path.resolve("dist",app),emptyOutDir:true}});
