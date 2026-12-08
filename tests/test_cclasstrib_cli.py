from brfiscal.__main__ import main


def test_cclasstrib_search_command(capsys):
    assert main(["cclasstrib", "buscar", "200003"]) == 0
    assert "200003" in capsys.readouterr().out


def test_cclasstrib_suggest_command(capsys):
    assert main(["cclasstrib", "sugerir", "10063011"]) == 0
    assert "200003" in capsys.readouterr().out
