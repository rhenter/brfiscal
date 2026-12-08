# Changelog

## 0.2.0

Preparada em 08/12/2026; ainda não publicada.

- CST-IBS/CBS e cClassTrib: espelho das 18 situações CST e 173 classificações da
  IT 2025.002 v1.71, com indicadores, percentuais de redução, documentos permitidos,
  vigências, fonte oficial e metadados do Ato Técnico Conjunto RFB/CGIBS nº 10/2026.
- Reforma IBS/CBS: sugestões por prefixo NCM para os Anexos I, VII, VIII e XV da LC
  214/2025, com exclusões legais e entre anexos; NCMs fora desses anexos sugerem
  a classificação de tributação integral `000001`.
- API pública `cclasstrib.get`, `search`, `cst` e `is_valid`, além de
  `reforma.suggest_by_ncm`; novos comandos `brfiscal cclasstrib buscar|sugerir`.
- Integração Django opcional: modelos `Cst` e `CClassTrib`, migração, carga idempotente
  e traduções `pt_BR`.
- Inclusão de scripts reproduzíveis para regenerar os espelhos usando as fontes oficiais.
- Espelhos CST/cClassTrib regenerados da planilha local IT 2025.002 v1.71 (abas
  `cClass 2026-09-01` e `CST 2026-09-01`), publicada pelo Ato Técnico Conjunto
  RFB/CGIBS nº 10/2026; datas seriais do Excel convertidas para ISO.

## 0.1.0

Publicada em 26/11/2026.

- NCM: espelho da tabela vigente (Res. Gecex nº 926/2026, vigente em 26/11/2026), validação,
  formatação, hierarquia, descrição completa e busca por descrição com sinônimos.
- CEST: importação dos anexos do Convênio ICMS 142/2018 direto da página do Confaz
  (ignora redações antigas e itens revogados), validação NCM↔CEST (um NCM pode ter
  vários CESTs) e importação alternativa via CSV.
- CLI `brfiscal info | atualizar | buscar`.
- Integração Django opcional: models, migration, comando `brfiscal_carregar`,
  `NcmField`, `CestField` e validadores.
