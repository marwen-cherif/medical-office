import configparser
import re
from pathlib import Path

from src.config import app_dir, load_config


def test_load_config(tmp_path: Path):
    config_file = tmp_path / "test_config.ini"
    config_content = """[paths]
output_format = pdf
output = my_custom_output

[mailjet]
api_key = test_key
api_secret = test_secret
from_email = test@example.com
from_name = Test Doctor
sandbox = true

[mail]
template_id = 12345
subject = Test Subject

[ai_provider_openai]
api_key = openai_key
base_url = https://api.openai.com/v1
model = gpt-4o

[ai_feature_prefill]
provider = openai
prompt = prompts/prefill.txt
enabled = true

[whatsapp]
message_repli = Custom WA message with <PRENOM> <NOM> and <DOCUMENT>.
"""
    config_file.write_text(config_content, encoding="utf-8")

    cfg = load_config(config_file)

    assert cfg.paths.output_format == "pdf"
    assert cfg.paths.output.name == "my_custom_output"
    assert cfg.mailjet.api_key == "test_key"
    assert cfg.mailjet.api_secret == "test_secret"
    assert cfg.mailjet.from_email == "test@example.com"
    assert cfg.mailjet.from_name == "Test Doctor"
    assert cfg.mailjet.sandbox is True

    assert cfg.mail.template_id == 12345
    assert cfg.mail.subject == "Test Subject"

    assert cfg.ai.provider("openai") is not None
    assert cfg.ai.provider("openai").api_key == "openai_key"
    assert cfg.ai.provider("openai").model == "gpt-4o"

    assert cfg.ai.feature("prefill") is not None
    assert cfg.ai.feature("prefill").provider == "openai"
    assert cfg.ai.feature("prefill").enabled is True

    assert (
        cfg.whatsapp.message_repli
        == "Custom WA message with <PRENOM> <NOM> and <DOCUMENT>."
    )


def test_load_config_fallback_whatsapp(tmp_path: Path):
    config_file = tmp_path / "test_config_fallback.ini"
    config_content = """[paths]
output_format = pdf
output = my_custom_output

[mailjet]
api_key = test_key
api_secret = test_secret
from_email = test@example.com
from_name = Test Doctor

[mail]
template_id = 12345
"""
    config_file.write_text(config_content, encoding="utf-8")
    cfg = load_config(config_file)
    assert (
        cfg.whatsapp.message_repli == "Bonjour <PRENOM> <NOM>, voici votre <DOCUMENT>."
    )
    assert cfg.prestataire_score.weight_delai == 0.50
    assert cfg.prestataire_score.bonus_avance_2j == 1.15


def test_default_config_has_no_secret():
    """L'installeur est public : le modèle embarqué ne doit contenir aucun secret."""
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(app_dir() / "config.default.ini", encoding="utf-8")
    filled = [
        f"[{section}] {name}"
        for section in cfg.sections()
        for name, value in cfg.items(section)
        if re.search(r"key|secret|token|password", name) and value
    ]
    assert cfg.has_option("mailjet", "api_secret")  # le fichier a bien été lu
    assert filled == []
