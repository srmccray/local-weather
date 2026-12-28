// Build-time constants from vite.config.ts `define` (TASK-0020).
declare const __BUILD_ID__: string;
declare const __SERVICE_WORKER__: boolean;

// Vite's eager raw glob, used by the stylesheet lint (TASK-0073). The project does not load
// `vite/client` types, so only this one overload is declared.
interface ImportMeta {
  glob(
    pattern: string,
    options: { query: "?raw"; import: "default"; eager: true },
  ): Record<string, string>;
}

declare module "*.css?raw" {
  const text: string;
  export default text;
}

// index.html as text, for the no-inline-code check (TASK-0053).
declare module "*.html?raw" {
  const text: string;
  export default text;
}
