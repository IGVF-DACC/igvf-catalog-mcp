"""Tests for the Claude Code plugin manifests and the skills they ship."""

import json
import re
from pathlib import Path

import pytest

from igvf_catalog_mcp import __version__
from igvf_catalog_mcp.server import list_tools

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text())
MARKETPLACE = json.loads((ROOT / '.claude-plugin' / 'marketplace.json').read_text())
SKILL_FILES = sorted((ROOT / 'skills').glob('*/SKILL.md'))
# Agent Skills spec: 1-64 lowercase letters, digits and single hyphens, not at either end.
SKILL_NAME_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


def skill_name(path):
    frontmatter = path.read_text().split('---')[1]
    return re.search(r'^name:\s*(\S+)\s*$', frontmatter, re.MULTILINE).group(1)


def test_plugin_runs_this_server_version():
    """The plugin pins the server released with it, so plugin and server versions move together."""
    server = PLUGIN['mcpServers']['igvf-catalog']

    assert PLUGIN['version'] == __version__
    assert server['command'] == 'uvx'
    assert server['args'] == [f'igvf-catalog-mcp=={__version__}']
    assert server['env'] == {'IGVF_CATALOG_API_URL': '${user_config.api_url}'}


def test_marketplace_lists_this_plugin():
    assert [(p['name'], p['source']) for p in MARKETPLACE['plugins']] == [(PLUGIN['name'], './')]


def test_skills_exist():
    assert len(SKILL_FILES) == 6


@pytest.mark.parametrize('path', SKILL_FILES, ids=lambda p: p.parent.name)
def test_skill_name_matches_its_directory(path):
    """The spec requires it, and the same name then works copied into ~/.claude/skills and in the plugin."""
    name = skill_name(path)

    assert SKILL_NAME_RE.match(name) and len(name) <= 64
    assert name.startswith('igvf-catalog-')
    assert name == path.parent.name


@pytest.mark.parametrize('path', SKILL_FILES, ids=lambda p: p.parent.name)
async def test_skill_names_registered_tools(path):
    """Skills name tools by their bare MCP names, which are the same however the server is installed."""
    tool_names = {tool.name for tool in await list_tools()}
    text = path.read_text()

    assert 'mcp__' not in text
    assert set(re.findall(r'\bigvf_catalog_\w+', text)) <= tool_names
