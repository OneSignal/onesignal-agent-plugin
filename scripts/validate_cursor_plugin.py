#!/usr/bin/env python3
"""Check the Grok Build (formerly Cursor) plugin package in this repository.

The check covers `.cursor-plugin/plugin.json`, `.cursor-plugin/marketplace.json`,
the shared `.mcp.json`, and every skill, rule, and command that the manifest declares.

Usage:
    validate_cursor_plugin.py              # check the working tree
    validate_cursor_plugin.py --self-test  # run the check against known-good and known-bad trees

Exit: 0 when the check passes, 1 when it fails, 2 on a usage error.

Python 3.7+, standard library only.
"""
import argparse
import json
import os
import posixpath
import re
import shutil
import sys
import tempfile

MANIFEST = ".cursor-plugin/plugin.json"
MARKETPLACE = ".cursor-plugin/marketplace.json"
# The host looks for mcp.json by default, so the manifest must name this file.
MCP_CONFIG = ".mcp.json"

# The identity of the published listing. A different name is a different plugin.
PLUGIN_NAME = "onesignal"
MCP_SERVER = "onesignal"
MCP_URL = "https://api.onesignal.com/mcp/oauth"

EXPECTED_SKILLS = ("setup", "credentials", "verify", "onesignal-setup")
EXPECTED_COMMANDS = ("setup-onesignal", "send-onesignal-test-notification", "debug-onesignal-delivery")
SAFETY_RULE = "onesignal-safety.mdc"
# Claude Code, Codex, and the Grok Build Terminal UI discover these folders at
# the plugin root. Components for this host only must stay out of them.
SHARED_ROOT_DIRS = ("commands", "rules", "agents", "hooks")

PATH_FIELDS = ("logo", "skills", "rules", "commands", "agents", "hooks", "mcpServers")
COMPONENT_FIELDS = ("skills", "rules", "commands", "agents", "hooks", "mcpServers", "variables")
COMPONENT_EXTENSIONS = (".md", ".mdc", ".markdown")
LOGO_EXTENSIONS = (".png", ".svg", ".jpg", ".jpeg", ".webp")
MIN_DESCRIPTION_WORDS = 5
# Built-in variables that the host expands in MCP config.
BUILTIN_VARIABLES = ("CURSOR_PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT")

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?$")
VARIABLE_RE = re.compile(r"\$\{([^}]*)\}")
KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$")
LINK_RE = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")

COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
# The parts of the tree that the check reads.
SELF_TEST_DIRS = (".cursor-plugin", "assets", "cursor", "references", "skills")


def repository_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def relpath(path, root):
    return os.path.relpath(path, root).replace(os.sep, "/")


def inside(path, root):
    real_root = os.path.realpath(root)
    return os.path.commonpath([os.path.realpath(path), real_root]) == real_root


def load_json(root, rel, findings):
    if not inside(os.path.join(root, rel), root):
        findings.append("%s resolves outside the package" % rel)
        return None
    try:
        data = json.loads(read_text(os.path.join(root, rel)))
    except (OSError, ValueError):
        findings.append("%s is missing or is not valid JSON" % rel)
        return None
    if not isinstance(data, dict):
        findings.append("%s is not a JSON object" % rel)
        return None
    return data


def resolve(root, value, context, findings):
    """Return the absolute path for a manifest path, or None with a finding."""
    if not isinstance(value, str) or not value:
        findings.append("%s must be a relative path (got %r)" % (context, value))
        return None
    if ("://" in value or "\\" in value or value.startswith(("/", "~"))
            or re.match(r"^[A-Za-z]:", value) or ".." in value.split("/")):
        findings.append("%s must be a relative path inside the package (got %r)" % (context, value))
        return None
    path = os.path.normpath(os.path.join(root, value))
    if not inside(path, root):
        findings.append("%s resolves outside the package (got %r)" % (context, value))
        return None
    if not os.path.exists(path):
        findings.append("%s points to %s, which does not exist" % (context, value))
        return None
    return path


def path_list(value):
    return value if isinstance(value, list) else [value]


# ---------------------------------------------------------------------------
# Frontmatter
# ---------------------------------------------------------------------------

def parse_scalar(value):
    """Return (text, error) for a one-line YAML scalar."""
    if value[0] == '"':
        try:
            return json.loads(value), None
        except ValueError:
            return None, "has an invalid double-quoted value"
    if value[0] == "'":
        if len(value) < 2 or not value.endswith("'") or "'" in value[1:-1].replace("''", ""):
            return None, "has an invalid single-quoted value"
        return value[1:-1].replace("''", "'"), None
    if value[0] in "[{&*!|>%@`#,":
        return None, "starts with %r; quote the value" % value[0]
    if ": " in value or value.endswith(":"):
        return None, "contains a colon that YAML reads as a mapping; quote the value"
    if " #" in value:
        return None, "contains ' #', which YAML reads as a comment; quote the value"
    return value, None


def parse_frontmatter(text):
    """Parse the YAML subset these files use. Return (fields, errors)."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return {}, ["frontmatter is missing"]
    try:
        end = lines.index("---", 1)
    except ValueError:
        return {}, ["frontmatter has no closing ---"]
    fields, errors = {}, []
    key = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] == " " and key is not None:
            item = line.strip()
            if isinstance(fields[key], list):
                if not item.startswith("- "):
                    errors.append("%s: expected a list item" % key)
                else:
                    fields[key].append(item[2:])
            elif isinstance(fields[key], str) and fields[key] in ("", ">", "|", ">-", "|-"):
                fields[key] = item
            else:
                fields[key] = "%s %s" % (fields[key], item)
            continue
        match = KEY_RE.match(line)
        if not match:
            errors.append("cannot parse frontmatter line %r" % line)
            key = None
            continue
        key, value = match.group(1), (match.group(2) or "").strip()
        if key in fields:
            errors.append("%s is repeated" % key)
        if not value:
            fields[key] = []
        elif value in (">", "|", ">-", "|-"):
            fields[key] = value
        else:
            parsed, error = parse_scalar(value)
            if error:
                errors.append("%s %s" % (key, error))
            fields[key] = parsed or ""
    return fields, errors


def check_frontmatter(root, path, required, findings):
    rel = relpath(path, root)
    if not inside(path, root):
        findings.append("%s resolves outside the package" % rel)
        return {}
    fields, errors = parse_frontmatter(read_text(path))
    findings.extend("%s: %s" % (rel, error) for error in errors)
    for key in required:
        value = fields.get(key)
        if not isinstance(value, str) or not value.strip():
            findings.append("%s: frontmatter needs a %s" % (rel, key))
    name = fields.get("name")
    if isinstance(name, str) and name and not KEBAB_RE.match(name):
        findings.append("%s: name must be lowercase kebab-case (got %r)" % (rel, name))
    return fields


# ---------------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------------

def component_files(path):
    if os.path.isfile(path):
        return [path]
    found = []
    for current, dirs, files in os.walk(path):
        dirs.sort()
        found.extend(os.path.join(current, name) for name in sorted(files) if name.endswith(COMPONENT_EXTENSIONS))
    return found


def skill_dirs(path):
    if os.path.isfile(os.path.join(path, "SKILL.md")):
        return [path]
    if not os.path.isdir(path):
        return []
    children = (os.path.join(path, name) for name in sorted(os.listdir(path)))
    return [child for child in children if os.path.isfile(os.path.join(child, "SKILL.md"))]


def check_links(root, path, findings):
    if not inside(path, root):
        return  # Already reported by check_frontmatter.
    for target in LINK_RE.findall(read_text(path)):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        resolved = os.path.join(os.path.dirname(path), target.split("#", 1)[0])
        if not inside(resolved, root) or not os.path.exists(resolved):
            findings.append("%s: link target %s does not resolve inside the package" % (relpath(path, root), target))


def check_names(kind, names, expected, findings):
    for name in sorted(set(n for n in names if names.count(n) > 1)):
        findings.append("duplicate %s name %r" % (kind, name))
    for name in expected:
        if name not in names:
            findings.append("%s %r is not exposed by %s" % (kind, name, MANIFEST))


def check_components(root, paths, findings):
    skills = []
    for base in paths.get("skills", []):
        found = skill_dirs(base)
        if not found:
            findings.append("%s: no skill found in %s" % (MANIFEST, relpath(base, root)))
        for directory in found:
            path = os.path.join(directory, "SKILL.md")
            name = check_frontmatter(root, path, ("name", "description"), findings).get("name")
            if isinstance(name, str) and name:
                skills.append(name)
                if name != os.path.basename(directory):
                    findings.append("%s: name %r must match its folder name" % (relpath(path, root), name))
            # The bundle gate checks the links in the shared skills/ folder.
            if not relpath(path, root).startswith("skills/"):
                check_links(root, path, findings)
    check_names("skill", skills, EXPECTED_SKILLS, findings)

    commands = []
    for base in paths.get("commands", []):
        for path in component_files(base):
            name = check_frontmatter(root, path, ("name", "description"), findings).get("name")
            if isinstance(name, str) and name:
                commands.append(name)
            check_links(root, path, findings)
    check_names("command", commands, EXPECTED_COMMANDS, findings)
    for name in sorted(set(skills) & set(commands)):
        findings.append("%r is both a skill name and a command name" % name)

    safety_rule_found = False
    for base in paths.get("rules", []):
        for path in component_files(base):
            fields = check_frontmatter(root, path, ("description",), findings)
            check_links(root, path, findings)
            if os.path.basename(path) == SAFETY_RULE:
                safety_rule_found = True
                if fields.get("alwaysApply") != "true":
                    findings.append("%s: alwaysApply must be true" % relpath(path, root))
    if not safety_rule_found:
        findings.append("rule %r is not exposed by %s" % (SAFETY_RULE, MANIFEST))

    for name in SHARED_ROOT_DIRS:
        if os.path.isdir(os.path.join(root, name)):
            findings.append("%s/ at the plugin root also loads in other hosts; move it under cursor/" % name)


# ---------------------------------------------------------------------------
# Manifests and MCP config
# ---------------------------------------------------------------------------

def check_description(value, context, findings):
    if not isinstance(value, str) or len(value.split()) < MIN_DESCRIPTION_WORDS:
        findings.append("%s: description must explain the plugin in %d words or more" % (context, MIN_DESCRIPTION_WORDS))


def check_mcp(root, manifest, findings):
    if posixpath.normpath(str(manifest.get("mcpServers"))) != MCP_CONFIG:
        findings.append("%s: mcpServers must be %r (got %r)" % (MANIFEST, MCP_CONFIG, manifest.get("mcpServers")))
    config = load_json(root, MCP_CONFIG, findings)
    if config is None:
        return
    servers = config.get("mcpServers")
    if not isinstance(servers, dict) or list(servers) != [MCP_SERVER] or not isinstance(servers[MCP_SERVER], dict):
        findings.append("%s: mcpServers must hold exactly one server, %r" % (MCP_CONFIG, MCP_SERVER))
        return
    server = servers[MCP_SERVER]
    if server.get("type") != "http" or "command" in server:
        findings.append("%s: OneSignal must use the hosted HTTP transport" % MCP_CONFIG)
    if server.get("url") != MCP_URL:
        findings.append("%s: url must be %s (got %r)" % (MCP_CONFIG, MCP_URL, server.get("url")))
    if "auth" in server:
        findings.append("%s: auth is not allowed; each host registers its own OAuth client" % MCP_CONFIG)
    if "headers" in server:
        findings.append("%s: headers are not allowed; the server uses OAuth" % MCP_CONFIG)

    variables = manifest.get("variables", {"type": "object", "properties": {}})
    if not isinstance(variables, dict) or variables.get("type") != "object" or not isinstance(variables.get("properties"), dict):
        findings.append("%s: variables must be an object schema with properties" % MANIFEST)
        declared = {}
    else:
        declared = variables["properties"]
    for name in sorted(set(VARIABLE_RE.findall(json.dumps(config)))):
        if name not in declared and name not in BUILTIN_VARIABLES:
            findings.append("%s: variable ${%s} is not declared in the variables schema of %s" % (MCP_CONFIG, name, MANIFEST))


def check_manifest(root, manifest, findings):
    if manifest.get("name") != PLUGIN_NAME:
        findings.append("%s: name must be %r (got %r)" % (MANIFEST, PLUGIN_NAME, manifest.get("name")))
    check_description(manifest.get("description"), MANIFEST, findings)
    if not isinstance(manifest.get("version"), str) or not SEMVER_RE.match(manifest["version"]):
        findings.append("%s: version must be a semantic version (got %r)" % (MANIFEST, manifest.get("version")))
    for field in ("logo", "skills", "rules", "commands"):
        if not manifest.get(field):
            findings.append("%s: %s is missing" % (MANIFEST, field))
    paths = {}
    for field in PATH_FIELDS:
        if not manifest.get(field):
            continue
        for value in path_list(manifest[field]):
            path = resolve(root, value, "%s: %s" % (MANIFEST, field), findings)
            if path:
                paths.setdefault(field, []).append(path)
    for path in paths.get("logo", []):
        if not os.path.isfile(path) or not path.lower().endswith(LOGO_EXTENSIONS):
            findings.append("%s: logo must be an image file committed to the repository" % MANIFEST)
    check_components(root, paths, findings)
    check_mcp(root, manifest, findings)


def check_marketplace(root, marketplace, manifest, findings):
    name = marketplace.get("name")
    if not isinstance(name, str) or not KEBAB_RE.match(name):
        findings.append("%s: name must be lowercase kebab-case (got %r)" % (MARKETPLACE, name))
    owner = marketplace.get("owner")
    if not isinstance(owner, dict) or not owner.get("name"):
        findings.append("%s: owner.name is missing" % MARKETPLACE)
    metadata = marketplace.get("metadata")
    if not isinstance(metadata, dict) or not SEMVER_RE.match(str(metadata.get("version"))):
        findings.append("%s: metadata.version must be a semantic version" % MARKETPLACE)
    elif "pluginRoot" in metadata:
        findings.append("%s: metadata.pluginRoot must be absent; the plugin is at the repository root" % MARKETPLACE)
    elif manifest is not None and metadata["version"] != manifest.get("version"):
        findings.append("%s: metadata.version %s differs from the version in %s" % (MARKETPLACE, metadata["version"], MANIFEST))
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list) or len(plugins) != 1 or not isinstance(plugins[0], dict):
        findings.append("%s: plugins must hold exactly one entry" % MARKETPLACE)
        return
    entry = plugins[0]
    context = "%s: plugins[0]" % MARKETPLACE
    if entry.get("name") != PLUGIN_NAME:
        findings.append("%s.name must be %r (got %r)" % (context, PLUGIN_NAME, entry.get("name")))
    check_description(entry.get("description"), context, findings)
    source = resolve(root, entry.get("source"), "%s.source" % context, findings)
    if source and os.path.realpath(source) != os.path.realpath(root):
        findings.append("%s.source must resolve to the repository root (got %r)" % (context, entry.get("source")))
    for field in COMPONENT_FIELDS + ("version",):
        if field in entry:
            findings.append("%s.%s must be absent; set it only in %s" % (context, field, MANIFEST))
    if manifest is not None and entry.get("description") != manifest.get("description"):
        findings.append("%s.description differs from the description in %s" % (context, MANIFEST))


def validate(root):
    findings = []
    manifest = load_json(root, MANIFEST, findings)
    if manifest is not None:
        check_manifest(root, manifest, findings)
    marketplace = load_json(root, MARKETPLACE, findings)
    if marketplace is not None:
        check_marketplace(root, marketplace, manifest, findings)
    return findings


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def edit_json(rel, change):
    def apply(root):
        path = os.path.join(root, rel)
        data = json.loads(read_text(path))
        change(data)
        write_text(path, json.dumps(data))
    return apply


def edit_text(rel, old, new):
    def apply(root):
        path = os.path.join(root, rel)
        text = read_text(path)
        if old not in text:
            raise AssertionError("%s does not contain %r" % (rel, old))
        write_text(path, text.replace(old, new, 1))
    return apply


def mcp_server(config):
    return config["mcpServers"][MCP_SERVER]


def link_external_command(root):
    target = os.path.join(os.path.dirname(root), "outside.md")
    write_text(target, "---\nname: outside\ndescription: External command\n---\n")
    os.symlink(target, os.path.join(root, "cursor", "commands", "outside.md"))


BAD_CASES = (
    ("external command link", link_external_command, "resolves outside the package"),
    ("local MCP command", edit_json(MCP_CONFIG, lambda c: mcp_server(c).update(command="local")), "hosted HTTP"),
    ("another plugin name", edit_json(MANIFEST, lambda m: m.update(name="OneSignal")), "plugin.json: name must be"),
    ("a short description", edit_json(MANIFEST, lambda m: m.update(description="Plugin")), "description must explain"),
    ("a parent path", edit_json(MANIFEST, lambda m: m.update(rules="../rules")), "relative path inside the package"),
    ("an absolute path", edit_json(MANIFEST, lambda m: m.update(commands="/tmp")), "relative path inside the package"),
    ("a missing path", edit_json(MANIFEST, lambda m: m.update(rules="cursor/none/")), "which does not exist"),
    ("a remote logo", edit_json(MANIFEST, lambda m: m.update(logo="https://example.com/logo.png")), "relative path inside the package"),
    ("no explicit MCP config", edit_json(MANIFEST, lambda m: m.pop("mcpServers")), "mcpServers must be '.mcp.json'"),
    ("a dropped skill folder", edit_json(MANIFEST, lambda m: m.update(skills="skills/")), "skill 'onesignal-setup' is not exposed"),
    ("a repeated skill folder", edit_json(MANIFEST, lambda m: m.update(skills=["skills/", "skills/setup", "cursor/skills/"])), "duplicate skill name"),
    ("a fixed OAuth client", edit_json(MCP_CONFIG, lambda c: mcp_server(c).update(auth={"CLIENT_ID": "other"})), "auth is not allowed"),
    ("an undeclared variable", edit_json(MCP_CONFIG, lambda c: mcp_server(c).update(note="${TOKEN}")), "${TOKEN} is not declared"),
    ("another marketplace source", edit_json(MARKETPLACE, lambda m: m["plugins"][0].update(source="cursor")), "must resolve to the repository root"),
    ("a stale marketplace version", edit_json(MARKETPLACE, lambda m: m["metadata"].update(version="0.0.0")), "differs from the version"),
    ("two marketplace entries", edit_json(MARKETPLACE, lambda m: m["plugins"].append(m["plugins"][0])), "exactly one entry"),
    ("missing frontmatter", edit_text("cursor/commands/debug-delivery.md", "---\n", ""), "frontmatter is missing"),
    ("invalid YAML", edit_text("cursor/commands/debug-delivery.md", "description: ", "description: Note: "), "quote the value"),
    ("a renamed skill", edit_text("cursor/skills/onesignal-setup/SKILL.md", "name: onesignal-setup", "name: other"), "must match its folder name"),
    ("an optional safety rule", edit_text("cursor/rules/" + SAFETY_RULE, "alwaysApply: true", "alwaysApply: false"), "alwaysApply must be true"),
    ("commands at the root", lambda root: os.makedirs(os.path.join(root, "commands")), "also loads in other hosts"),
)


def self_test(source):
    findings = validate(source)
    if findings:
        print("self-test: current tree -> FAILS:\n  %s" % "\n  ".join(findings))
        return False
    print("self-test: current tree -> passes")
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        for index, (label, change, needle) in enumerate(BAD_CASES):
            tree = os.path.join(tmp, str(index))
            os.makedirs(tree)
            for name in SELF_TEST_DIRS:
                shutil.copytree(os.path.join(source, name), os.path.join(tree, name), ignore=COPY_IGNORE)
            shutil.copy2(os.path.join(source, MCP_CONFIG), os.path.join(tree, MCP_CONFIG))
            change(tree)
            findings = validate(tree)
            if any(needle in finding for finding in findings):
                print("self-test: %s -> rejected as expected" % label)
            else:
                print("self-test: %s -> FAIL, expected %r, got %r" % (label, needle, findings))
                ok = False
            shutil.rmtree(tree)
    return ok


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--self-test", action="store_true", help="run the check against known-good and known-bad trees")
    args = parser.parse_args(argv)
    root = repository_root()
    if args.self_test:
        return 0 if self_test(root) else 1
    findings = validate(root)
    if findings:
        print("cursor plugin check FAILED:", file=sys.stderr)
        for finding in findings:
            print("  " + finding, file=sys.stderr)
        return 1
    print("cursor plugin check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
