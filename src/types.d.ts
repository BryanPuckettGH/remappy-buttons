declare module "*/changes.json" {
  const changes: { version: string; date?: string; changes: string[] }[];
  export default changes;
}
declare module "*.svg" {
  const content: string;
  export default content;
}

declare module "*.png" {
  const content: string;
  export default content;
}

declare module "*.jpg" {
  const content: string;
  export default content;
}
