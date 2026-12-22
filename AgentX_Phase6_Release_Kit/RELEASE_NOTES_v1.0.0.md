# AgentX v1.0.0 — Release Notes

## Included capabilities

- Persistent PDF storage and document management
- Multi-document retrieval-based Q&A with source/page references
- Offline document summarisation and Markdown export
- Smart Study Workspace for study packs and revision
- Advanced Agent orchestration and tool routing
- Task planning, conversation persistence, and activity tracking

## Release gate

The project is ready for a local v1.0.0 release only after the complete test
suite and the manual acceptance checklist pass on the user's machine.

## Known boundaries

- Generative AI features require a correctly configured eligible provider.
- Offline retrieval/summarisation is extractive and may miss nuance; verify
  important claims against original source pages.
- Scanned PDFs may require OCR before their text can be searched.
- This local student app is not yet a hardened public multi-user service.
