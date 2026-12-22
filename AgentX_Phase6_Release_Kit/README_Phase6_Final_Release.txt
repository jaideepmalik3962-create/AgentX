AGENTX — PHASE 6: FINAL RELEASE & PRODUCTION READINESS
=====================================================

This phase is a release-preparation kit. It does not replace app.py or any
existing service. Keep your working Phase 5 code and your data folder.

1. BACK UP THE PROJECT
----------------------
Close Streamlit with Ctrl+C. Make a copy of the entire AgentX folder, or at
minimum back up app.py, services, tests, and data. Never commit data/documents,
API credentials, or private PDFs to a public repository.

2. RUN THE RELEASE CHECK
------------------------
Open PowerShell in the AgentX project root and run:

    .\.venv\Scripts\Activate.ps1
    powershell -ExecutionPolicy Bypass -File .\scripts\release_check.ps1

The script compiles the Python source files and runs the complete pytest suite.
It does not install packages, change files, or modify your database.

3. MANUAL ACCEPTANCE CHECKLIST
------------------------------
[ ] App launches with: python -m streamlit run app.py
[ ] Dashboard loads without an exception.
[ ] Existing tasks and conversations remain visible.
[ ] Upload a PDF; it appears in Document Intelligence.
[ ] Restart the app; the PDF is restored.
[ ] Ask a question across two PDFs and inspect source/page references.
[ ] Generate a document summary and export it.
[ ] Build a study pack and review its flashcards/questions.
[ ] Test calculator and the Advanced Agent routing.
[ ] Delete a test PDF and confirm it is removed from the index.
[ ] Confirm no credentials or private PDFs are in Git changes.

4. SECURITY & DATA HANDLING
---------------------------
- Do not paste API keys into chat, source code, screenshots, or GitHub.
- Keep provider credentials in the app's supported local secrets mechanism.
- Keep .env, .streamlit/secrets.toml, data/, and local databases out of Git.
- Do not publish uploaded PDFs unless you have permission to share them.
- Treat offline answers and extracted summaries as study aids; verify important
  facts against the cited source pages.

5. GITHUB RELEASE
-----------------
Before pushing, inspect:

    git status --short
    git diff --check

Review every changed/untracked file. Do not use git add . blindly. Stage only
source code, tests, and safe documentation. Exclude secrets, local databases,
PDFs, virtual environments, caches, and generated exports.

Suggested release tag after all checks pass: v1.0.0
Suggested commit message: Prepare AgentX v1.0.0 release

6. IMPORTANT
------------
This kit does not claim the application is production-hardened for public
multi-user hosting. The current project is a local student application. Before
public deployment, add authentication, per-user data isolation, upload quotas,
server-side secret management, backups, monitoring, and deployment-specific
security review.
