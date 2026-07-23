# dicom-tools

Composable Axiom nodes for deterministic, offline DICOM (Digital Imaging and
Communications in Medicine — the medical-imaging **file format**, distinct
from clinical data-exchange standards like FHIR/HL7v2) header/metadata
parsing, geometry inspection, and PHI de-identification. Wraps
[pydicom](https://github.com/pydicom/pydicom) (MIT, zero required
dependencies).

Built for the [Axiom](https://axiomide.com) marketplace, handle
`christiangeorgelucas`.

## Use it from your agent or app

Every node in this package is a **live, auto-scaling API endpoint** on the
[Axiom](https://axiomide.com) marketplace — call it from an AI agent or your own
code, with nothing to self-host.

**📦 See it on the marketplace:**
https://dev.axiomide.com/marketplace/christiangeorgelucas/dicom-tools@0.1.0

**Hook it up to an AI agent (MCP).** Add Axiom's hosted MCP server to any MCP
client and every node becomes a typed tool your agent can call — search the
catalog, inspect a schema, and invoke it directly.

```bash
# Claude Code
claude mcp add --transport http axiom https://api.axiomide.com/mcp \
  --header "Authorization: Bearer $AXIOM_API_KEY"
```

Claude Desktop, Cursor, or any config-based client:

```json
{
  "mcpServers": {
    "axiom": {
      "type": "http",
      "url": "https://api.axiomide.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_AXIOM_API_KEY" }
    }
  }
}
```

**Call it from the CLI.**

```bash
axiom invoke christiangeorgelucas/dicom-tools/ParseDicomMetadata --input '{ ... }'
```

**Call it over HTTP.**

```bash
curl -X POST https://api.axiomide.com/invocations/v1/nodes/christiangeorgelucas/dicom-tools/0.1.0/ParseDicomMetadata \
  -H "Authorization: Bearer $AXIOM_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{ ... }'
```

> Input/output schema for each node is on the marketplace page above, or via
> `axiom inspect node christiangeorgelucas/dicom-tools/ParseDicomMetadata`.

### Get started free

Install the CLI:

```bash
# macOS / Linux — Homebrew
brew install axiomide/tap/axiom

# macOS / Linux — install script
curl -fsSL https://raw.githubusercontent.com/AxiomIDE/axiom-releases/main/install.sh | sh
```

**Windows:** download the `windows/amd64` `.zip` from the
[releases page](https://github.com/AxiomIDE/axiom-releases/releases), unzip it,
and put `axiom.exe` on your `PATH`.

Then `axiom version` to verify, `axiom login` (GitHub or Google) to authenticate,
and create an API key under **Console → API Keys**. Docs and sign-up at
**[axiomide.com](https://axiomide.com)**.

## Scope

Every node operates on a DICOM file's **header/metadata only** — pixel data
is never decoded or returned, keeping every node's input/output well within
Axiom's ~4 MiB node message transport cap.

## Nodes

- **ParseDicomMetadata** — parse a file's full header into structured data
  elements plus convenience fields (UIDs, modality, patient ID, manufacturer,
  transfer syntax).
- **GetImageGeometry** — report image-plane/pixel geometry (rows/columns,
  bits allocated/stored, pixel spacing, window center/width, rescale
  slope/intercept, frame count) without ever touching pixel data.
- **BuildDicomHierarchy** — group a batch of files into their Study -> Series
  -> Instance tree, the way a PACS worklist would.
- **FlagPhiTags** — scan against a curated subset of the DICOM PS3.15 Basic
  Application Level Confidentiality Profile attribute table and report every
  PII/PHI-bearing element present.
- **DeidentifyDicom** — apply that same profile: blank/remove PHI elements
  and replace UIDs with a deterministic derived UID (safe to call more than
  once for the same execution).
- **ValidateDicomFile** — check DICOM well-formedness (preamble/magic,
  parseability, mandatory identifying elements).
- **ConvertDicomToJson** / **ConvertJsonToDicom** — round-trip a dataset
  to/from the DICOM JSON Model (PS3.18 Annex F), as used by DICOMweb
  QIDO-RS/WADO-RS APIs.
- **LookupDicomTag** — look up any tag or keyword in the standard PS3.6 data
  dictionary.

## What's deliberately out of scope

- Pixel data extraction/decoding (compressed transfer syntaxes need
  `pylibjpeg`/`gdcm`, some of which carry GPL-licensed optional components —
  see the license note below).
- The full ~250-entry official PS3.15 confidentiality profile table — this
  package implements a curated, well-documented subset covering the most
  commonly cited PHI-bearing attributes. See the package retrospective for
  the complete list of what was left out and why.
- Structured Report (SR) document trees and nested-sequence PHI scanning.

## License

MIT. `pydicom` itself is MIT-licensed with **zero required runtime
dependencies** (pure Python/stdlib). Optional pydicom extras that add pixel
codec support (`pylibjpeg-libjpeg`, GPL v3) are **not** used by this package
and are not in `requirements.txt`.
