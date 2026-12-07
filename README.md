# IGVF Catalog MCP Server

An MCP (Model Context Protocol) server providing LLM-friendly access to the IGVF Catalog genomics knowledge graph.

## Features

- **Smart Entity Lookup**: Auto-detects entity type from ID patterns (genes, variants, proteins, etc.)
- **Genomic Region Search**: Flexible region format parsing with multi-entity queries
- **Relationship Discovery**: Find eQTLs, GWAS associations, protein interactions, and more
- **ID Translation**: Convert between variant ID formats (rsID, SPDI, HGVS, etc.)
- **Data Source Discovery**: Dynamically discover available datasets and filters

## Installation

### Claude Code plugin (recommended for Claude Code)

The `igvf-catalog` plugin installs the MCP server and the [skills](#skills) in one step. It needs [uv](https://docs.astral.sh/uv/getting-started/installation/) on your `PATH`, because Claude Code starts the server with `uvx`, which downloads it and its dependencies from PyPI into uv's cache the first time.

```
/plugin install igvf-catalog --marketplace IGVF-DACC/igvf-catalog-mcp
```

On Claude Code before 2.1.275, add the marketplace first:

```
/plugin marketplace add IGVF-DACC/igvf-catalog-mcp
/plugin install igvf-catalog@igvf-dacc
```

The plugin has one setting, `api_url` (default `https://api.catalogkg.igvf.org`), which you can change in `/plugin` or with `claude plugin configure igvf-catalog`. Each plugin version runs the server version of the same number (`uvx igvf-catalog-mcp==<version>`). Third-party marketplaces don't update automatically unless you turn it on in `/plugin`; run `/plugin marketplace update igvf-dacc` to get a new version.

Use either the plugin or a manually registered server, not both: Claude Code loads both, so every tool and skill appears twice. Remove a manual setup with `claude mcp remove igvf-catalog` and delete any skills copied into `~/.claude/skills/`. In permission rules, the plugin's tools are named `mcp__plugin_igvf-catalog_igvf-catalog__<tool>`; with a manually registered server named `igvf-catalog` they are `mcp__igvf-catalog__<tool>`.

### Manual setup (any MCP client)

The server is published on PyPI as [`igvf-catalog-mcp`](https://pypi.org/project/igvf-catalog-mcp/). Run it without installing anything using [uv](https://docs.astral.sh/uv/):

```bash
uvx igvf-catalog-mcp
```

or install it with pip and run the `igvf-catalog-mcp` command:

```bash
pip install igvf-catalog-mcp
igvf-catalog-mcp
```

To use it from an MCP client such as Claude Desktop or Claude Code, register it as a stdio server:

```json
{
  "mcpServers": {
    "igvf-catalog": {
      "command": "uvx",
      "args": ["igvf-catalog-mcp"]
    }
  }
}
```

## Usage

Configure the API URL (optional):

```bash
export IGVF_CATALOG_API_URL=https://api.catalogkg.igvf.org  # default
# or for development:
export IGVF_CATALOG_API_URL=https://catalog-api-dev.demo.igvf.org
export IGVF_CATALOG_API_URL=http://localhost:2023
```

`/api` is appended to the URL if it is not already there.

## Tools

### 1. `igvf_catalog_get_entity`
Look up any entity by ID with automatic type detection.

```json
{"id": "BRCA1"}
{"id": "rs12345"}
{"id": "ENSG00000141510"}
{"id": "lupus", "hint": "disease", "limit": 50, "page": 1}
{"id": "Gnai3", "organism": "Mus musculus"}
{"id": "HBA_HUMAN", "hint": "protein"}
```

Gene symbols and protein names (name, UniProt entry name or UniProt full name) match exactly, case-insensitively;
other names given with a `hint` are searched and can match many entities.

Genes, transcripts, proteins and variants are looked up in Homo sapiens unless `organism` is `"Mus musculus"`. Mouse
Ensembl IDs (`ENSMUSG…`, `ENSMUST…`, `ENSMUSP…`) are always looked up in mouse, and a UniProt accession or protein
name with no human match (e.g. `Q9DC51`) is retried in mouse, with a `note` saying so.

### 2. `igvf_catalog_search_region`
Find all entities within a genomic region.

```json
{"region": "chr17:41000000-42000000"}
```

### 3. `igvf_catalog_find_associations`
Discover relationships between entities.

```json
{"entity_id": "TP53", "relationship": "regulatory"}
{"entity_id": "lupus", "relationship": "genetic", "hint": "disease"}
{"entity_id": "Q9DC51", "relationship": "physical"}
```

`find_associations` takes the same optional `organism` as `get_entity`, with the same handling of mouse Ensembl IDs
and the same mouse retry for UniProt accessions and protein names. Only physical (protein-protein, gene-gene),
transcription and gene-genomic element regulatory relationships have Mus musculus data. For a mouse entity,
human-only endpoints are skipped and listed in `query_metadata`, and the response has a top-level `organism`.

### 4. `igvf_catalog_find_ld`
Find variants in linkage disequilibrium with a query variant.

```json
{"variant_id": "rs429358", "ancestry": "EUR", "r2_threshold": 0.8}
```

### 5. `igvf_catalog_resolve_id`
Convert between identifier formats.

```json
{"id": "rs80357906"}
{"id": "Q9DC51"}
```

`resolve_id` takes the same optional `organism` as `get_entity`.

### 6. `igvf_catalog_list_sources`
Discover available data sources and edge endpoints. Without arguments it lists the source categories and every edge endpoint (key, path, entity types, the `find_associations` relationship types that query it, and organisms). A `category` adds the endpoints with data from its sources; an `endpoint` key gives that endpoint's valid `source`, `method` and `label` values, filters and maximum page size.

```json
{"category": "gene_expression"}
{"endpoint": "genes_genes"}
```

## Resources

The server also offers four MCP resources that clients can read for background:

| URI | Content |
|---|---|
| `igvf://schemas/gene` | Fields of a gene returned by `igvf_catalog_get_entity` (JSON) |
| `igvf://schemas/variant` | Fields of a variant returned by `igvf_catalog_get_entity` (JSON) |
| `igvf://guide/identifiers` | Identifier formats the tools recognize, and the coordinate system |
| `igvf://examples/queries` | Example tool calls with what they return |

## Skills

Skills are pre-packaged Claude Code workflows that combine multiple tools into guided analyses. Invoke them directly with `/skill-name` in a Claude Code session (e.g., `/igvf-catalog-variant-report rs429358`). The agent can independently invoke the skills when they are relevant.

The [plugin](#claude-code-plugin-recommended-for-claude-code) includes the skills. Its commands are also available with the plugin prefix, e.g. `/igvf-catalog:igvf-catalog-variant-report`. Without the plugin, copy the desired skill directories from `skills/` into `~/.claude/skills/` (or wherever you store your Claude Code skills). The skills name tools by their MCP names (`igvf_catalog_get_entity`, …), which are the same however the server is installed.

### `/igvf-catalog-variant-report`
Interpret a genetic variant's biological significance — disease associations, eQTLs, pharmacogenomics, coding impact, and linkage disequilibrium. Produces a structured summary of what a variant does and which conditions it's linked to.

### `/igvf-catalog-gene-dossier`
Build a comprehensive profile of a gene — disease links, regulatory elements, protein interactions, pathways, and transcript isoforms. Useful when you want a full picture of a gene's biology and clinical relevance.

### `/igvf-catalog-dissect-locus`
Identify the causal gene(s) at a GWAS locus by integrating LD proxies, eQTL evidence, and overlapping regulatory elements. Takes a GWAS lead variant and returns a ranked list of candidate genes with supporting evidence.

### `/igvf-catalog-regulatory-landscape`
Map how a gene is regulated — cis-regulatory elements, eQTL variants driving its expression, and tissue-specific patterns. Highlights which regulatory variants converge on disease associations.

### `/igvf-catalog-disease-genes`
Map the genetic architecture of a disease — causal genes, shared biological pathways, protein interaction networks, and potential therapeutic targets. Useful for understanding the gene network underlying a trait or condition.

### `/igvf-catalog-ld-compare`
Compare linkage disequilibrium structure for a variant across ancestries (EUR, AFR, EAS, SAS). Useful for assessing PRS portability, identifying ancestry-specific tag SNPs, and understanding population differences in LD.

## Development

Install from a clone with the development extras and run the linter and tests:

```bash
pip install -e ".[dev]"
ruff check
pytest
```

The tests run offline. `tests/test_contract.py` checks that every API method and parameter the server uses exists in the generated client, so it fails when the catalog API drops or renames something the server relies on. Its spec checks always run, against the OpenAPI spec that ships in the installed client (no setup needed): the endpoint configuration must agree with the spec, and every client method must either be used by the server or be listed in `UNUSED_CLIENT_METHODS` with a reason, so a new catalog endpoint fails the tests until someone decides about it.

## Architecture

The server consists of:
- **Tools**: 6 MCP tools for genomics queries
- **Services**: API client, edge endpoint registry, ID parser, region parser
- **Resources**: Entity schemas and examples

API calls go through [`igvf-catalog-async-client`](https://github.com/IGVF-DACC/igvf-catalog-async-python-client), the async Python client generated from the IGVF Catalog OpenAPI spec. `services/edge_config.py` maps each relationship to a generated client method. The client package also ships the processed spec it was generated from; `services/catalog_spec.py` reads it, and the endpoint paths, maximum page sizes, organisms and valid `source`, `label` and `method` values come from it rather than being copied by hand.

## Versioning

The release segment `X.Y.Z` of the MCP server's version always equals the IGVF Catalog version it targets, and the server pins an exact `igvf-catalog-async-client` version of the same catalog release. When the catalog is released, the release job pins `igvf-catalog-async-client==X.Y.Z`, sets the same version in `src/igvf_catalog_mcp/__init__.py`, and publishes to PyPI.

Fixes to the MCP server between catalog releases are published by hand as `X.Y.Z.postN` (for example `1.3.0.post1`): set the version in `src/igvf_catalog_mcp/__init__.py`, then either publish a GitHub release or run the "Publish to PyPI" workflow with `workflow_dispatch`.

The Claude Code plugin has the same version: `.claude-plugin/plugin.json` sets `version` and runs `uvx igvf-catalog-mcp==<version>`, and `tests/test_plugin.py` fails if either differs from `__version__`. Change all three together, and publish to PyPI as soon as the change reaches `main`: plugin users get the plugin from `main` and the server from PyPI, so the plugin's server can't start until that version is published.

The pin may also be a client post-release `X.Y.Z.postN`, which repackages the same API (for example `igvf-catalog-async-client==1.3.0.post1`, the first client that ships the OpenAPI spec the server reads). The MCP server's `.postN` numbers are independent of the client's: MCP `1.3.0.post2` may pin client `1.3.0.post1`. Change the pin by hand; `==X.Y.Z` doesn't match `X.Y.Z.postN`.

The `dev` branch tracks `igvf-catalog@dev`; its CI installs the async client from the client repo's `dev` branch.

## License

MIT
