
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import requests
from bs4 import BeautifulSoup


# ============================================================
# CONFIGURATION
# ============================================================

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "nomic-embed-text"
CODING_MODEL = "ollama_chat/qwen2.5-coder:3b"

DATABASE = Path("knowledge.json")
CONTEXT = Path("rag_context.md")
LOCAL_KNOWLEDGE = Path("docs/mqtt_data_dictionary.md")

CHUNK_SIZE = 1200
TOP_K = 5
MAX_ATTEMPTS = 3

# Group 09 MQTT configuration
MQTT_BROKER = "mqtt.digi2t.uz"
MQTT_PORT = 8883
MQTT_TOPIC_PREFIX = "group09/#"
MQTT_TOPICS = [MQTT_TOPIC_PREFIX]
MQTT_USE_TLS = True
MQTT_USERNAME = None
MQTT_PASSWORD = None

# Group 09 application files
PROJECT_FILES = [
    "app.py",
    "mqtt_service.py",
    "device_manager.py",
    "database.py",
    "models.py",
    "analytics.py",
    "config.py",
    "templates/index.html",
    "static/css/style.css",
    "static/js/dashboard.js",
    "tests/test_app.py",
    "tests/test_mqtt.py",
    "tests/test_database.py",
    "requirements.txt",
]

DOCUMENTATION = [
    "https://docs.python.org/3.12/tutorial/controlflow.html",
    "https://docs.python.org/3.12/tutorial/datastructures.html",
    "https://docs.python.org/3.12/tutorial/errors.html",
    "https://docs.python.org/3.12/library/json.html",
    "https://eclipse.dev/paho/files/paho.mqtt.python/html/index.html",
    "https://flask.palletsprojects.com/en/stable/quickstart/",
    "https://flask.palletsprojects.com/en/stable/testing/",
    "https://docs.python.org/3.12/library/threading.html",
    "https://docs.python.org/3.12/library/queue.html",
    "https://docs.python.org/3.12/library/concurrent.futures.html",
    "https://dev.mysql.com/doc/connector-python/en/",
    "https://matplotlib.org/stable/users/index.html",
    "https://docs.pytest.org/en/stable/how-to/assert.html",
    "https://docs.pytest.org/en/stable/how-to/fixtures.html",
]

os.chdir(Path(__file__).resolve().parent)
os.environ["OLLAMA_API_BASE"] = OLLAMA_URL


# ============================================================
# RAG: EMBEDDINGS
# ============================================================

def embed(texts):

    response = requests.post(
        OLLAMA_URL + "/api/embed",
        json={
            "model": EMBED_MODEL,
            "input": texts
        },
        timeout=300
    )

    response.raise_for_status()

    return response.json()["embeddings"]


# ============================================================
# RAG: BUILD KNOWLEDGE BASE
# ============================================================

def build_knowledge():

    records = []
    sources = []

    # Local Group 09 MQTT data dictionary
    if LOCAL_KNOWLEDGE.exists():

        print("Reading local knowledge:", LOCAL_KNOWLEDGE)

        local_text = LOCAL_KNOWLEDGE.read_text(
            encoding="utf-8"
        )

        if local_text.strip():
            sources.append(
                (str(LOCAL_KNOWLEDGE), local_text)
            )

    else:

        print(
            "WARNING: MQTT data dictionary not found:",
            LOCAL_KNOWLEDGE
        )

    # Download online technical documentation
    for url in DOCUMENTATION:

        print("Downloading:", url)

        try:

            response = requests.get(
                url,
                timeout=60
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            for tag in soup.select(
                "script, style, nav, header, footer"
            ):
                tag.decompose()

            main = soup.find("main") or soup.body

            if main is None:
                print("WARNING: No page content:", url)
                continue

            page_text = main.get_text(
                " ",
                strip=True
            )

            if page_text.strip():
                sources.append((url, page_text))

        except requests.RequestException as error:

            print("WARNING: Could not download:", url)
            print(error)

    # Split documents and generate embeddings
    for source, document_text in sources:

        chunks = [
            document_text[i:i + CHUNK_SIZE]
            for i in range(
                0,
                len(document_text),
                CHUNK_SIZE - 200
            )
        ]

        for start in range(0, len(chunks), 16):

            batch = chunks[start:start + 16]

            vectors = embed([
                "search_document: " + chunk
                for chunk in batch
            ])

            for chunk, vector in zip(batch, vectors):

                records.append({
                    "source": source,
                    "text": chunk,
                    "embedding": vector
                })

    if not records:

        raise RuntimeError(
            "Knowledge base is empty. "
            "Check Ollama and documentation sources."
        )

    DATABASE.write_text(
        json.dumps(records),
        encoding="utf-8"
    )

    print("Indexed chunks:", len(records))


# ============================================================
# RAG: RETRIEVE DOCUMENTATION
# ============================================================

def retrieve(task):

    if not DATABASE.exists():

        raise FileNotFoundError(
            "Knowledge base not found. "
            "Run agent.py --index first."
        )

    records = json.loads(
        DATABASE.read_text(encoding="utf-8")
    )

    if not records:
        raise RuntimeError("Knowledge base is empty.")

    query = np.array(
        embed(["search_query: " + task])[0]
    )

    vectors = np.array([
        record["embedding"]
        for record in records
    ])

    scores = (vectors @ query) / (
        np.linalg.norm(vectors, axis=1)
        * np.linalg.norm(query)
        + 1e-12
    )

    indexes = np.argsort(scores)[-TOP_K:][::-1]

    sections = [
        "# Retrieved Technical Documentation"
    ]

    for index in indexes:

        record = records[index]

        print("Retrieved:", record["source"])

        sections.append(
            "Source: " + record["source"]
            + "\n\n" + record["text"]
        )

    CONTEXT.write_text(
        "\n\n---\n\n".join(sections),
        encoding="utf-8"
    )


# ============================================================
# COMMAND EXECUTION
# ============================================================

def run(command):

    try:

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
            check=False
        )

        output = result.stdout + result.stderr

        if output:
            print(output)

        return result.returncode, output

    except FileNotFoundError as error:

        message = f"Command not found: {error}"

        print(message)

        return 1, message


# ============================================================
# PROJECT VALIDATION
# ============================================================

def test_project():

    missing = [
        name for name in PROJECT_FILES
        if not Path(name).is_file()
    ]

    # An incomplete project is allowed during initial generation.
    if missing:

        message = (
            "Project files still need to be created: "
            + ", ".join(missing)
        )

        print(message)

        return 0, message

    python_files = [
        name for name in PROJECT_FILES
        if name.endswith(".py")
    ]

    code, output = run([
        sys.executable,
        "-m",
        "py_compile",
        *python_files
    ])

    if code != 0:
        return code, output

    code, output = run([
        sys.executable,
        "-m",
        "pytest",
        "-q"
    ])

    if code != 0:
        return code, output

    return run([
        sys.executable,
        "-c",
        "from app import app; "
        "assert app.test_client().get('/').status_code == 200"
    ])


# ============================================================
# AI CODING AGENT
# ============================================================

def generate_code(task):

    for directory in (
        "templates",
        "static/css",
        "static/js",
        "tests",
        "docs",
    ):

        Path(directory).mkdir(
            parents=True,
            exist_ok=True
        )

    command = [
        "aider",
        "--model", CODING_MODEL,
        "--edit-format", "whole",
        "--map-tokens", "0",
        "--no-analytics",
        "--no-auto-commits",
        "--no-dirty-commits",
        "--yes-always",
    ]

    read_files = [
        "rag_context.md",
        "docs/mqtt_data_dictionary.md",
        "config.py",
        "mqtt_service.py",
        "device_manager.py",
        "database.py",
        "models.py",
        "analytics.py",
        "tests/test_app.py",
        "tests/test_mqtt.py",
        "tests/test_database.py",
    ]

    for filename in read_files:

        if Path(filename).is_file():
            command.extend(["--read", filename])

    instructions = (
        "Build and maintain Group 09 Urban Air Quality Monitoring. "

        "Use Flask, MQTT over TLS, broker mqtt.digi2t.uz:8883, "
        "anonymous authentication, and subscribe only to group09/#. "

        "Support station01, station02 and station03. "

        "Follow docs/mqtt_data_dictionary.md for the observed JSON "
        "schema with 5 metadata and 12 telemetry fields. "

        "Validate payloads, timestamps, device IDs and finite numeric "
        "telemetry. Use thread-safe MQTT processing. "

        "Use MySQL for selected readings and events, with duplicate "
        "protection on (topic, run_id, sequence). "

        "Use Matplotlib for historical charts. "

        "Build a Flask dashboard with live status, stale-data handling, "
        "configurable documented classroom thresholds, analytics "
        "and event history. "

        "Include offline Pytest tests with mocked MQTT and isolated "
        "database access. Never require a live broker for tests. "

        "Do not invent regulatory thresholds. "

        "Keep credentials out of source control. "

        "Do not modify agent.py or agent_original.py. "

        "Do not remove or weaken existing tests. Add or update tests "
        "when necessary and explain the changes. "

        "Implement only the requested task. Preserve working code. "

        "\n\nRequested task:\n"
        + task
    )

    command.extend([
        "--message",
        instructions,
        *PROJECT_FILES,
    ])

    try:

        result = subprocess.run(
            command,
            check=False
        )

        return result.returncode

    except FileNotFoundError:

        print("Aider executable was not found.")

        return 1


# ============================================================
# GIT PUBLISHING
# ============================================================

def publish_to_git(task):

    code, result = run([
        "git",
        "rev-parse",
        "--is-inside-work-tree"
    ])

    if code != 0:

        print("Git repository is not initialized.")
        print("Changes remain local.")

        return

    code, output = run([
        "git",
        "diff",
        "--cached",
        "--quiet"
    ])

    if code == 1:

        print(
            "There are already staged changes. "
            "Review them before publishing."
        )

        return

    if code not in (0, 1):

        print("Could not inspect staged Git changes.")

        return

    code, remote_url = run([
        "git",
        "remote",
        "get-url",
        "origin"
    ])

    if code != 0 or not remote_url.strip():

        print("No Git remote 'origin' configured.")
        print("Changes remain local.")

        return

    files = PROJECT_FILES + [
        "agent.py",
        "Dockerfile",
        "Jenkinsfile",
        "README.md",
        "CONTRIBUTIONS.md",
        "TEAM_GUIDE.md",
        "ARCHITECTURE.md",
        "docs/mqtt_data_dictionary.md",
        "database/init.sql",
    ]

    files = [
        filename for filename in files
        if Path(filename).is_file()
    ]

    if not files:

        print("No Group 09 project files found.")

        return

    code, output = run([
        "git",
        "add",
        *files
    ])

    if code != 0:

        print("Git add failed.")

        return

    print("\nReviewing staged changes...")

    run([
        "git",
        "--no-pager",
        "diff",
        "--cached"
    ])

    run([
        "git",
        "status",
        "--short"
    ])

    answer = input(
        "\nCommit and push changes to GitHub? (y/n): "
    )

    if answer.strip().lower() != "y":

        run(["git", "reset"])

        print("Changes remain local.")

        return

    code, branch = run([
        "git",
        "branch",
        "--show-current"
    ])

    if code != 0 or not branch.strip():

        print("Unable to determine Git branch.")

        return

    commands = [
        [
            "git",
            "commit",
            "-m",
            "Group 09: " + task
        ],
        [
            "git",
            "push",
            "origin",
            branch.strip()
        ]
    ]

    for command in commands:

        code, output = run(command)

        if code != 0:

            print("Git operation failed.")

            return

    print("Code pushed successfully.")
    print("Jenkins can detect the repository update.")


# ============================================================
# MAIN WORKFLOW
# ============================================================

def main():

    if "--index" in sys.argv:

        build_knowledge()

        return

    print("\nChecking Group 09 project...")

    code, output = test_project()

    if code != 0:

        print(
            "Existing checks reported errors. "
            "The agent will be asked to address them."
        )

    task = input("\nEnter development task: ")

    if not task.strip():
        return

    if not DATABASE.exists():

        print("\nKnowledge base not found. Building it...")

        build_knowledge()

    print("\nRetrieving documentation...")

    retrieve(task)

    prompt = (
        task
        + "\nUse the retrieved documentation as reference."
        + "\nPreserve existing functionality."
        + "\nDo not remove or weaken existing tests."
        + "\nAdd or update tests when necessary."
        + "\n\nMQTT Configuration:\n"
        + f"Broker: {MQTT_BROKER}\n"
        + f"Port: {MQTT_PORT}\n"
        + f"TLS: {MQTT_USE_TLS}\n"
        + f"Topics: {', '.join(MQTT_TOPICS)}"
    )

    for attempt in range(1, MAX_ATTEMPTS + 1):

        print(
            f"\nAttempt {attempt}/{MAX_ATTEMPTS}"
        )

        code = generate_code(prompt)

        if code != 0:

            print("Aider execution failed.")

            return

        code, output = test_project()

        missing = [
            filename for filename in PROJECT_FILES
            if not Path(filename).is_file()
        ]

        if code == 0 and not missing:

            print("\nAll automated checks passed.")

            break

        if missing:

            output += (
                "\nMissing required files: "
                + ", ".join(missing)
            )

        prompt = (
            task
            + "\nCorrect the following errors:\n"
            + output[-4000:]
            + "\nDo not remove or weaken existing tests."
            + "\nAdd or update tests when necessary."
            + "\n\nMQTT Configuration:\n"
            + f"Broker: {MQTT_BROKER}\n"
            + f"Port: {MQTT_PORT}\n"
            + f"Topics: {', '.join(MQTT_TOPICS)}"
        )

    else:

        print("Maximum correction attempts reached.")
        print("Changes were not pushed to GitHub.")

        return

    publish_to_git(task)


if __name__ == "__main__":

    main()
