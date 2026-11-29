/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_API_URL: string
}
interface ImportMeta {
  readonly env: ImportMetaEnv
}

declare module 'react-cytoscapejs' {
  import type { ComponentType } from 'react'
  const CytoscapeComponent: ComponentType<any>
  export default CytoscapeComponent
}
