"""Start UCI with settings from a Render secret and a persistent data disk."""

import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit

APP = Path("/app")
CONFIGURATION = Path("/etc/secrets/uci-render-configuration.json")


def private_json(path: Path, content: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as output:
        temporary = Path(output.name)
        json.dump(content, output)
        output.flush()
        os.fsync(output.fileno())
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def configure(bundle: dict, home: Path) -> None:
    from deeptutor.services.config import get_model_catalog_service, get_runtime_settings_service
    from deeptutor.services.setup import init_user_directories

    admin = bundle["admin"]
    redis = bundle["redis_url"]
    catalog = bundle["catalog"]
    providers = bundle["providers"]
    if not admin.get("username") or not admin.get("password"):
        raise ValueError("Initial administrator credentials are required.")
    endpoint = urlsplit(redis)
    if endpoint.scheme not in {"redis", "rediss"} or not endpoint.hostname:
        raise ValueError("A valid Render Key Value URL is required.")
    if not catalog["services"]["llm"].get("active_model_id"):
        raise ValueError("The deployment requires an active chat model.")

    init_user_directories(home)
    settings = get_runtime_settings_service()
    auth = settings.load_auth(include_process_overrides=False)
    settings.save_auth({**auth, "enabled": True, "cookie_secure": True})
    system = settings.load_system(include_process_overrides=False)
    settings.save_system({
        **system,
        "backend_port": 8001,
        "frontend_port": 3782,
        "sandbox_allow_subprocess": False,
        "disable_ssl_verify": False,
        "next_public_api_base": "",
        "next_public_api_base_external": "",
    })
    integrations = settings.load_integrations(include_process_overrides=False)
    settings.save_integrations({
        **integrations,
        "turn_coordination": {
            **integrations["turn_coordination"],
            "backend": "redis",
            "redis_url": redis,
            "key_prefix": "uci",
        },
    })
    models = get_model_catalog_service()
    if not models.load()["services"]["llm"].get("active_model_id"):
        models.save(catalog)

    from deeptutor.services.auth import add_user, is_first_user

    if is_first_user():
        add_user(admin["username"], admin["password"], role="admin")
    state = home / "data" / "system"
    state.mkdir(parents=True, exist_ok=True)
    private_json(state / "render-provider-settings.json", providers)



def sandbox_command(arguments: list[str]) -> list[str]:
    command = ["/usr/bin/bwrap", "--clearenv"]
    for index, argument in enumerate(arguments):
        command.append(argument)
        if arguments[max(0, index - 2):index + 1] == ["--ro-bind", "/etc", "/etc"]:
            command.extend(["--tmpfs", "/etc/secrets"])
    return command


def main() -> None:
    if sys.argv[1:2] == ["sandbox"]:
        command = sandbox_command(sys.argv[2:])
        os.execv(command[0], command)

    os.environ["DEEPTUTOR_HOME"] = str(APP)
    if sys.argv[1:] == ["backend"]:
        config = APP / "data" / "system" / "render-provider-settings.json"
        providers = json.loads(config.read_text(encoding="utf-8"))
        backend = "/app/start-backend.sh"
        os.execve(backend, [backend], {**os.environ, **providers})

    try:
        configure(json.loads(CONFIGURATION.read_text(encoding="utf-8")), APP)
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise SystemExit(f"UCI Render bootstrap could not finish ({type(error).__name__}).") from None

    startup = "/app/entrypoint.sh"
    os.execve(startup, [startup], {
        **os.environ,
        "BACKEND_HOST": "127.0.0.1",
        "FRONTEND_HOST": "0.0.0.0",
    })


if __name__ == "__main__":
    main()
