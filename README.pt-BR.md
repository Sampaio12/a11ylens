# A11yLens

**Verificador estático de acessibilidade para HTML — 24 regras baseadas na WCAG, zero dependências, pronto para CI.**

O A11yLens varre arquivos `.html` (um arquivo ou uma árvore de diretórios) e aponta
problemas reais de acessibilidade: imagens sem texto alternativo, campos de formulário
sem label, links sem texto discernível, níveis de título pulados, ids duplicados,
atributos ARIA inválidos, viewport que bloqueia o zoom e mais. Cada problema cita o
critério WCAG correspondente, tem severidade e compõe uma nota por arquivo (0–100)
que pode barrar o CI. Usa só a biblioteca padrão do Python 3.10+ — scripts da página
nunca são executados.

## Uso rápido

```bash
pip install .                  # a partir do clone
a11ylens scan ./site           # varre a árvore inteira
a11ylens scan ./site --format json --output report.json
a11ylens scan ./site --min-score 80   # gate de CI
a11ylens rules                 # lista as 24 regras
```

Códigos de saída: `0` sem erros · `1` com erros ou abaixo do `--min-score` ·
`2` erro de uso/caminho/configuração. Configuração opcional em `a11ylens.json`
(desativar regras, mudar severidades) — ver `a11ylens.example.json`.

README completo em inglês: [`README.md`](README.md) · Matriz de testes: [`TESTES.md`](TESTES.md)

## Licença

MIT — © Marcelo Sampaio.
