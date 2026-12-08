from brfiscal.fontes.reforma import converter_html


def test_converter_preserves_full_codes_exclusions_and_cross_annex_rules():
    source = """
    <a name="anexo1"></a><table><tr><td>ITEM</td><td>DESCRIÇÃO</td></tr>
    <tr><td>1</td><td>Produtos dos códigos 07.02.00.00 e 1006.30.</td></tr></table>
    <a name="anexo7"></a><table><tr><td>ITEM</td><td>DESCRIÇÃO</td></tr>
    <tr><td>1</td><td>Produtos 0306.1, exceto 0306.11 e produtos do Anexo I.</td></tr></table>
    <a name="anexo8"></a><table><tr><td>ITEM</td><td>DESCRIÇÃO</td></tr>
    <tr><td>1</td><td>Produtos do código 3401.11.90.</td></tr></table>
    <a name="anexo15"></a><table><tr><td>ITEM</td><td>DESCRIÇÃO</td></tr>
    <tr><td>1</td><td>Produtos 0709.00, exceto a subposição 0709.5.</td></tr></table>
    """

    _, itens = converter_html(source)

    assert len(itens) == 4
    assert itens[0]["ncm"] == ["07020000", "100630"]
    assert itens[1]["ncm"] == ["03061"]
    assert itens[1]["excecoes_ncm"] == ["030611"]
    assert itens[1]["exclui_anexos"] == ["I"]
    assert itens[3]["ncm"] == ["070900"]
    assert itens[3]["excecoes_ncm"] == ["07095"]
