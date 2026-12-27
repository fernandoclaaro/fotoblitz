# Como contribuir

Obrigado pelo interesse! Sugestões, relatos de erro e código são bem-vindos.

## Relatar um erro ou sugerir algo

Abra uma [issue](https://github.com/fernandoclaaro/fotoblitz/issues) dizendo:
- o que você fez, o que esperava e o que aconteceu;
- versão do FotoBlitz (aparece no título da janela) e do Windows;
- se possível, o tipo de foto (JPG, HEIC…) e de pasta (disco do PC, pendrive, rede).

**Nunca anexe fotos pessoais.** Se precisar mostrar um caso, use uma imagem qualquer da internet com licença livre.

## Preparar o ambiente

```powershell
git clone https://github.com/fernandoclaaro/fotoblitz.git
cd fotoblitz
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]" --extra-index-url https://download.pytorch.org/whl/cpu
python scripts\export_model.py
pytest
```

## Regras do projeto

- **Segurança das fotos em primeiro lugar:** nenhuma mudança pode apagar uma foto que a pessoa não viu na tela, nem apagar de vez (sempre Lixeira ou a pasta `FotoBlitz - Apagadas`). Repetidas só são movidas.
- **Offline:** nada de chamadas de rede, contas, chaves de API ou serviços de IA na nuvem.
- **Português do Brasil** em toda a interface.
- **Testes:** toda mudança de comportamento vem com teste (`pytest`). A lógica fica em `src/fotoblitz/core`, `review` e `analysis` (sem Qt) para ser fácil de testar; a interface em `src/fotoblitz/ui` é fina.
- Testes usam imagens geradas na hora (veja `tests/conftest.py`), nunca fotos reais.

## Estrutura

```
src/fotoblitz/
  core/       varredura da pasta, abrir fotos, estado (.fotoblitz), Lixeira
  review/     lógica da revisão (o que pode ser apagado)
  analysis/   repetidas, parecidas, borradas, prints, pessoas (YOLO ONNX), análise em segundo plano
  ui/         telas (PySide6)
scripts/      exportar o modelo, calibrar limiares, gerar ícone
packaging/    PyInstaller + Inno Setup
```

## Enviar código

1. Faça um fork e crie um branch (`git checkout -b minha-melhoria`).
2. Rode `pytest` antes de enviar.
3. Abra um Pull Request explicando o que muda e por quê.

Ao contribuir, você concorda que seu código seja distribuído sob a licença [AGPL-3.0](LICENSE).
