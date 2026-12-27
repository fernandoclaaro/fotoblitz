<p align="center">
  <img src="src/fotoblitz/assets/icon.png" width="120" alt="Ícone do FotoBlitz">
</p>

<h1 align="center">FotoBlitz</h1>

<p align="center"><b>Revise milhares de fotos em minutos: 1 mantém, 2 apaga.</b></p>

<p align="center">
  <a href="https://github.com/fernandoclaaro/fotoblitz/releases/latest"><b>⬇ Baixar para Windows</b></a>
  &nbsp;·&nbsp; Grátis &nbsp;·&nbsp; Código aberto &nbsp;·&nbsp; 100% no seu PC, sem internet
</p>

<p align="center">
  <img src="docs/imagens/revisao.png" width="720" alt="Tela de revisão do FotoBlitz">
</p>

---

## O que faz

Você escolhe uma pasta e o FotoBlitz mostra **uma foto por vez, em tela cheia**. Você aperta **1** para manter ou **2** para apagar, e já vem a próxima. Dá para passar por milhares de fotos numa tarde.

Se quiser, ele também **analisa a pasta** (no seu próprio computador) e separa os grupos que quase sempre são lixo, para você revisar esses primeiro:

| Grupo | O que é | Como vem |
|---|---|---|
| **Repetidas** | Cópias idênticas da mesma foto | **Nunca apaga.** Um botão move as cópias extras para a pasta `Repetidas` e deixa uma de cada no lugar |
| **Parecidas** | Fotos de rajada, quase iguais, tiradas segundos uma da outra | Lado a lado: a mais nítida vem marcada para manter, você escolhe |
| **Sem pessoa** | Fotos sem ninguém (comprovantes, paisagens aleatórias, coisas) | Já marcadas para apagar: aperte 1 nas que quiser salvar |
| **Duvidosas** | Só parte de alguém aparece (pé, mão, perna) | Já marcadas para apagar |
| **Borradas ou escuras** | Tremidas ou quase pretas | Já marcadas para apagar |
| **Prints de tela** | Capturas de tela de verdade | Já marcadas para apagar |

Funciona com **JPG, PNG, HEIC (iPhone), WEBP, GIF, BMP e TIFF**. Vídeos e outros arquivos são ignorados e nunca tocados.

<p align="center">
  <img src="docs/imagens/painel.png" width="640" alt="Painel da pasta com os grupos">
</p>

## Download

1. Baixe o **`FotoBlitz-Setup-x.y.z.exe`** em [Releases](https://github.com/fernandoclaaro/fotoblitz/releases/latest).
2. Abra o instalador. Não precisa ser administrador.
3. Abra o **FotoBlitz** pelo atalho na Área de Trabalho.

> **Aviso do Windows (SmartScreen):** como o programa é novo e não é assinado, o Windows pode mostrar "O Windows protegeu o computador". Clique em **Mais informações** → **Executar assim mesmo**. O código está todo aqui para quem quiser conferir.

Requisitos: Windows 10 ou 11 (64 bits).

## Como usar

1. Clique em **Escolher pasta**. Se ela tiver subpastas com fotos, o programa pergunta se você quer incluí-las.
2. No painel, escolha:
   - **Revisar agora**: todas as fotos, uma a uma, nada marcado;
   - **Analisar**: roda em segundo plano (pode ir revisando enquanto isso) e os grupos aparecem conforme ficam prontos.
3. Revise. Quando terminar, aperte **F** e confirme: as fotos marcadas vão para a **Lixeira**.
4. Clique em **Encerrar** para ver o resumo (quantas revisou, apagou e quanto espaço liberou).

Dá para fechar no meio e continuar depois: o progresso fica salvo.

### Teclas

| Tecla | O que faz |
|---|---|
| **1** | Manter |
| **2** | Apagar |
| **←** / **→** | Voltar / pular |
| **F** | Finalizar: manda as marcadas para a Lixeira (pede confirmação) |
| **Esc** | Sair da revisão (o progresso fica salvo) |

Na tela de **Parecidas**: clique troca entre manter/apagar, duplo clique amplia, **Enter** vai para o próximo grupo.

<p align="center">
  <img src="docs/imagens/parecidas.png" width="640" alt="Tela de fotos parecidas lado a lado">
</p>

## Segurança

- **Nada é apagado sem você ver e confirmar.** Fotos que vêm marcadas para apagar só são apagadas se apareceram na sua tela.
- **Nada é apagado de vez.** Tudo vai para a Lixeira do Windows, de onde dá para recuperar.
- Em **pendrive, cartão de memória ou pasta de rede** (que não têm Lixeira), as fotos são **movidas** para a subpasta `FotoBlitz - Apagadas`. Você apaga essa pasta quando quiser. O mesmo acontece se a Lixeira do disco for pequena demais para o lote ou estiver configurada para apagar na hora.
- Segurar uma tecla não passa fotos sem você ver, e não dá para marcar uma foto que ainda está carregando.
- Se uma foto for trocada por outra com o mesmo nome fora do programa, a marcação antiga não vale para a nova.
- **Repetidas nunca são apagadas**, só movidas para a pasta `Repetidas`, com um registro de qual é cópia de qual.
- As fotos nunca saem da pasta que você escolheu.

## Privacidade

- Roda **100% no seu computador**. Não usa internet, não envia nada para lugar nenhum.
- **Sem conta, sem login, sem chave de API, sem IA na nuvem.** A detecção de pessoas é feita por um modelo pequeno (YOLO) que vem dentro do instalador.
- O progresso de cada pasta fica numa pasta escondida `.fotoblitz` dentro dela. As configurações (pastas recentes) ficam em `%APPDATA%\FotoBlitz`.

## Deu problema?

- Abra o **Prompt de Comando** e rode `"%LOCALAPPDATA%\Programs\FotoBlitz\FotoBlitz.exe" --diagnostico`. O programa confere se tudo funciona no seu PC e grava o resultado em `%APPDATA%\FotoBlitz\diagnostico.txt`.
- Erros inesperados ficam registrados em `%APPDATA%\FotoBlitz\erros.txt`.
- Abra uma [issue](https://github.com/fernandoclaaro/fotoblitz/issues) com esses dois arquivos (eles não contêm fotos).

## Rodar pelo código

Precisa de Python 3.12.

```powershell
git clone https://github.com/fernandoclaaro/fotoblitz.git
cd fotoblitz
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]" --extra-index-url https://download.pytorch.org/whl/cpu
python scripts\export_model.py      # baixa o YOLO11n-pose e converte para ONNX (só na 1ª vez)
python -m fotoblitz                 # abre o programa
pytest                              # roda os testes
```

Para gerar o instalador: instale o [Inno Setup 6](https://jrsoftware.org/isinfo.php) e rode `powershell -ExecutionPolicy Bypass -File packaging\build.ps1`. O resultado sai em `dist\`.

Quer ajudar? Veja o [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

[AGPL-3.0](LICENSE). Você pode usar, estudar, modificar e distribuir, desde que mantenha o código aberto sob a mesma licença.

## Créditos

- Detecção de pessoas: [Ultralytics YOLO11](https://github.com/ultralytics/ultralytics) (AGPL-3.0), rodando com [ONNX Runtime](https://onnxruntime.ai/).
- Interface: [Qt for Python (PySide6)](https://doc.qt.io/qtforpython/).
- Fotos HEIC: [pillow-heif](https://github.com/bigcat88/pillow_heif). Lixeira: [Send2Trash](https://github.com/arsenetar/send2trash). O hash das fotos parecidas segue o algoritmo pHash do [ImageHash](https://github.com/JohannesBuchner/imagehash).
