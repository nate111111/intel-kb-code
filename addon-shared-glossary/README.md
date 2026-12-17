# intel-kb add-on: Shared glossary design (16 Dec 2026)

A design document, not yet built. Nothing in the existing install changes by bringing this in.

## What is in it

- `Shared glossary for agents across KBs.md` / `.docx`: the design for a glossary that agents
  can use across connected KBs (core terms, domain packs, KB-local terms; proposed lint,
  `define` tool and build steps). Both files hold the same content.
- One diagram in the live doc did not export and is not in either file; ask for it separately
  if you need it.
- `SHA256SUMS.txt`: checksums of both documents above.
- `README.md`: this file.

## What is decided and what is not

Nate decided the three-layer shape (core, domain packs, KB-local terms) on 16 Dec 2026.
Everything else in the document — the lint rule, the `define` tool, the build steps — is a
proposed default, not yet approved. Read it as a brief to react to, not a spec to build from
yet. Nothing has been built inside from this document.

## How to bring it in

Clone just this branch, separately from the install folder:

    git clone -b addon/shared-glossary-design --single-branch <this repo's inside URL> C:\intel-kb-glossary-design

Check the files (PowerShell):

    Get-FileHash 'Shared glossary for agents across KBs.md' -Algorithm SHA256
    Get-FileHash 'Shared glossary for agents across KBs.docx' -Algorithm SHA256

Each hash must match the matching line in `SHA256SUMS.txt`.
