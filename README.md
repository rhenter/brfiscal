# brfiscal

[![Python](https://img.shields.io/pypi/pyversions/brfiscal.svg)](https://pypi.org/project/brfiscal/) [![PyPI Version](https://img.shields.io/pypi/v/brfiscal.svg)](https://pypi.org/project/brfiscal/) [![PyPI License](https://img.shields.io/pypi/l/brfiscal.svg)](https://pypi.org/project/brfiscal/) [![GitHub Actions Status](https://github.com/rhenter/brfiscal/actions/workflows/ci.yml/badge.svg)](https://github.com/rhenter/brfiscal/actions/workflows/ci.yml) [![coverage](https://raw.githubusercontent.com/rhenter/brfiscal/badges/coverage.svg)](https://github.com/rhenter/brfiscal/actions/workflows/ci.yml) [![Open Source? Yes!](https://badgen.net/badge/Open%20Source%3F/Yes%21/blue)](https://github.com/rhenter/brfiscal)

Tabelas fiscais brasileiras para Python, com **espelho local versionado** das fontes
oficiais, **busca por descrição** e **validação**. Funciona em qualquer projeto Python;
a integração com Django é opcional.

> Status: alpha (0.2.0). NCM, CEST, CST-IBS/CBS e cClassTrib embutidas. CFOP,
> CST/CSOSN de ICMS, PIS/COFINS e outras tabelas continuam no roadmap.

## Por que

Quem cadastra produto ou confere nota de entrada raramente sabe qual NCM ou CEST usar,
e o código errado vira imposto errado. As tabelas oficiais existem, mas estão espalhadas
em portais diferentes, em formatos diferentes, sem API estável. A `brfiscal` traz essas
tabelas para dentro do seu projeto, com data de vigência, e oferece funções simples
para validar e sugerir códigos.

## Instalação

```bash
# com uv
uv add brfiscal              # só Python
uv add "brfiscal[django]"    # com a app Django

# com pip
pip install brfiscal
pip install "brfiscal[django]"
```

## Uso

```python
from brfiscal import ncm, cest

ncm.validar("1905.31.00")                 # True  (8 dígitos e existe na tabela vigente)
ncm.obter("19059090").descricao           # 'Outros'
ncm.obter("19059090").descricao_completa  # 'Produtos de padaria ... > Outros > Outros'
ncm.formatar("19053100")                  # '1905.31.00'

for r in ncm.buscar("creme dental colgate 90g", limite=3):
    print(r.item.codigo_formatado, r.pontuacao, r.item.descricao)
# 3306.10.00 0.9 Dentifrícios (dentífricos)

cest.para_ncm("19053100")                 # todos os CESTs que listam esse NCM
cest.validar_par("19053100", "1705700")   # ValidacaoPar(situacao=..., sugestoes=(...))

ncm.metadados()  # Metadados(vigencia='2026-11-26', ato='Resolução Gecex nº 926/2026', ...)
```

### IBS/CBS: CST e cClassTrib

```python
from datetime import date

from brfiscal import cclasstrib, reforma

item = cclasstrib.get("200003")
item.cst                         # '200'
item.nome                        # nome oficial da classificação
item.p_red_ibs, item.p_red_cbs   # percentuais da tabela
item.indicadores                 # indicadores ind_g* oficiais
item.documentos                  # documentos fiscais permitidos

cclasstrib.cst("200")            # descrição do CST-IBS/CBS
cclasstrib.search("alimentação humana", document="NFCe")
cclasstrib.is_valid(
    "200", "200003", on=date(2026, 9, 1), document="NFCe"
)                                # (True, None) ou (False, motivo)

reforma.suggest_by_ncm("1006.30")
# [{'cclasstrib': '200003', 'cst': '200', 'anexo': 'I', 'motivo': ...}]
```

`cclasstrib.get` retorna os dados oficiais da IT 2025.002 v1.71, incluindo as
vigências, os indicadores e a disponibilidade por documento. `is_valid` retorna
motivos estáveis (`code_not_found`, `out_of_validity`, `cst_mismatch` ou
`document_not_allowed`) para pares que não podem ser usados na data/documento.

`reforma.suggest_by_ncm` procura prefixos NCM nos Anexos I, VII, VIII e XV da LC
214/2025, aplica exclusões explícitas e referências entre anexos, e retorna todas
as classificações que correspondem. Quando o NCM não está nesses anexos, sugere
`000001` (tributação integral). Restrições legais ligadas a características do
produto que não podem ser inferidas somente pelo NCM permanecem na descrição do
item: confirme o enquadramento do produto com a contabilidade.

### Importante: a busca **sugere**, não decide

- A busca compara o nome do produto com o texto oficial da NCM (mais uma lista de
  sinônimos de varejo, como "refrigerante" e "mussarela"). Use o resultado como
  sugestão para uma pessoa confirmar.
- Um NCM pode ter **mais de um CEST**. `cest.validar_par` devolve as alternativas
  para o usuário escolher pela descrição do produto.
- A lib não calcula tributo. Alíquotas e regimes dependem de UF, regime do contribuinte
  e legislação que muda; isso fica no seu sistema.

## Espelho local e atualização

Os dados vêm dentro do pacote (`brfiscal/dados/*.json.gz`), com a data de vigência e o
ato legal de origem. Cada versão da lib traz a tabela vigente na data de publicação.
Para atualizar sem esperar uma nova versão:

```bash
export BRFISCAL_DADOS=/var/lib/brfiscal
brfiscal atualizar ncm      # baixa do Portal Único Siscomex
brfiscal atualizar cest     # lê a página do Convênio ICMS 142/2018 no Confaz
brfiscal atualizar cclasstrib  # baixa a planilha oficial CST/cClassTrib
brfiscal info               # mostra vigência de cada tabela
brfiscal buscar ncm "papel higienico"
brfiscal cclasstrib buscar "alimentação humana"
brfiscal cclasstrib sugerir 10063011
```

Se `BRFISCAL_DADOS` (ou `brfiscal.configurar(caminho)`) tiver um espelho, ele tem
prioridade sobre o embutido.

| Tabela | Fonte oficial | Formato |
| --- | --- | --- |
| NCM | Receita Federal / Portal Único Siscomex | JSON |
| CEST | Convênio ICMS 142/2018 (Confaz), anexos II a XXVI | HTML |
| CST/cClassTrib | IT 2025.002 v1.71 (SVRS; Ato Técnico Conjunto RFB/CGIBS nº 10/2026, publicado em 28/10/2026) | XLSX |
| Anexos de redução IBS/CBS | Lei Complementar nº 214/2025, texto oficial do Planalto | HTML |

## Django

Suporta Django 4.2 a 6.1 (Python 3.10 a 3.14; Django 6.x exige Python 3.12+).

```python
INSTALLED_APPS = [..., "brfiscal.contrib.django"]
```

```bash
python manage.py migrate
python manage.py brfiscal_carregar            # carrega todas as tabelas do espelho no banco
python manage.py brfiscal_carregar cclasstrib # carrega CSTs e cClassTrib
python manage.py brfiscal_carregar --baixar   # baixa as tabelas oficiais antes de carregar
```

Models: `Ncm`, `Cest`, `CestNcm` (NCMs/prefixos de cada CEST), `Cst`,
`CClassTrib` e `VersaoTabela`. A carga é idempotente: atualiza o que mudou e marca
`ativo=False` o que saiu da tabela; carregar `CClassTrib` também atualiza seus CSTs.

Campos e validadores para os seus models:

```python
from brfiscal.contrib.django.fields import NcmField, CestField
from brfiscal.contrib.django.validators import ValidadorNcmCest

class Produto(models.Model):
    ncm = NcmField()
    cest = CestField(blank=True)

    def clean(self):
        ValidadorNcmCest()(self.ncm, self.cest)
```

## Roadmap

- [x] NCM com hierarquia, descrição completa e vigência
- [x] CEST: importação dos anexos II a XXVI do Convênio 142/2018
- [x] CST-IBS/CBS e cClassTrib (IT 2025.002 v1.71), com vigência e indicadores
- [x] Sugestões por NCM para os Anexos I, VII, VIII e XV da LC 214/2025
- [ ] CFOP, com conversão saída → entrada (5102 → 1102)
- [ ] CST/CSOSN de ICMS, CST de PIS/COFINS e IPI
- [ ] Natureza da receita PIS/COFINS (tabelas 4.3.x do SPED), ligada ao NCM
- [ ] cBenef por UF, enquadramento do IPI, código ANP, unidades de medida
- [ ] Busca melhor: base de exemplos "nome do produto → NCM" contribuída pela comunidade

## Desenvolvimento

O projeto usa [uv](https://docs.astral.sh/uv/):

```bash
make deps      # uv sync: cria o .venv com as dependências de desenvolvimento
make test      # pytest
make lint      # ruff
make release   # build, twine check, tag com a versão do CHANGELOG.md e upload no PyPI
```

Para regenerar os dados de desenvolvimento, use as planilhas e o HTML oficiais já
baixados localmente:

```bash
python scripts/importar_cclasstrib.py /caminho/Tabela-IT-2025.002-v1.71.xlsx
python scripts/importar_anexos_lc214.py /caminho/lcp214.htm
```

Esses comandos atualizam somente os espelhos locais. A versão `0.2.0` está em
preparação e não foi publicada no PyPI.

A versão do pacote vem do primeiro `## X.Y.Z` do `CHANGELOG.md` (`make version` mostra).

Veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Aviso

Os dados vêm de publicações oficiais, mas podem estar desatualizados ou conter erros
de conversão. Confira sempre com a legislação e com sua contabilidade. Licença MIT,
sem garantias.
