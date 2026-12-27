from fotoblitz import config


def test_defaults_and_save():
    assert config.load()["recentes"] == []
    assert config.premark_notice_seen() is False
    config.set_premark_notice_seen()
    assert config.premark_notice_seen() is True


def test_recent_max_8_most_recent_first(tmp_path):
    for i in range(10):
        config.add_recent(tmp_path / f"p{i}")
    config.add_recent(tmp_path / "p3")
    rec = config.load()["recentes"]
    assert len(rec) == 8 and rec[0].endswith("p3") and rec.count(rec[0]) == 1


def test_corrupt_config_is_ignored():
    config.config_path().parent.mkdir(parents=True, exist_ok=True)
    config.config_path().write_text("{quebrado", encoding="utf-8")
    assert config.load()["recentes"] == []
