# 📓 AdvancedNotes (sem IA, apenas o readme que fiz com IA por que tenho preguiça de descrever o projeto.)

Um bloco de notas com visual de **caderno de papel de verdade** e muito mais recursos que o Bloco de Notas do Windows. Feito para ser **leve**: dá para deixá-lo aberto enquanto você joga sem pesar no PC.

Escrito em **Python + Tkinter**, sem Electron, sem navegador embutido e **sem nenhuma dependência externa**.

> 📸 *Coloque aqui um print do app: `![AdvancedNotes](docs/screenshot.png)`*

---

## ✨ Recursos

### Visual de caderno
- Papel **pautado**, **quadriculado** ou **liso**
- **Margem vermelha** opcional, com o texto começando depois dela
- Linhas do papel alinhadas ao texto, mesmo ao rolar ou trocar a fonte
- Temas: **branco**, **amarelado** e **escuro**, além de cor de papel personalizada
- Cor, espessura e espaçamento das linhas configuráveis

### Edição
- Cor do texto e marca-texto na seleção
- Negrito, itálico, sublinhado e tachado
- **Limite de caracteres por linha** com quebra automática, como uma linha de caderno
- Buscar e substituir, desfazer e refazer
- Contador de palavras, caracteres e posição do cursor

### 🔤 Fontes
Botão **Fontes** com a lista de todas as fontes instaladas e **preview ao vivo**. As fontes de caderno (Segoe Print, Ink Free, Segoe Script, Comic Sans) aparecem no topo. O padrão é a **Segoe Print**.

### 🤖 Automação: cor por palavra
Defina palavras que ganham cor automaticamente quando você as digita. Por exemplo, ao escrever `cabra`, a palavra fica rosa.

- Cor do texto e, opcionalmente, cor de fundo para cada palavra
- Opção de colorir só palavras inteiras (`cabra` colore, `cabras` não)
- Ignora maiúsculas e minúsculas
- Pode ser ligada e desligada a qualquer momento
- As regras ficam salvas

### Pensado para usar durante jogos
- **Sempre no topo**
- **Transparência** ajustável da janela
- **Modo leve**, que desliga as linhas do papel
- Sem timers rodando o tempo todo e sem threads: o app só trabalha quando você digita, rola a tela ou muda algo

### Organização
- **Abas** para várias notas ao mesmo tempo (clique do meio fecha a aba)
- **Salvamento automático** 5 segundos depois de você parar de digitar, com recuperação das notas ao reabrir
- Lembra tamanho e posição da janela e todas as configurações

---

## 🚀 Como usar

### Requisitos
- Windows 10 ou 11
- [Python 3.8+](https://www.python.org/downloads/) (marque **Add Python to PATH** na instalação). O Tkinter já vem com o instalador oficial.

### Rodando direto
```
python AdvancedNotes.pyw
```
Ou dê dois cliques em `AdvancedNotes.pyw`.

### Gerando um .exe
Dê dois cliques em `Gerar_EXE.bat`, ou rode manualmente:
```
pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name AdvancedNotes AdvancedNotes.pyw
```
O executável fica em `dist\AdvancedNotes.exe`.

> ⚠️ Executáveis gerados com PyInstaller às vezes disparam alertas falsos em antivírus. Se isso incomodar, use o `.pyw` diretamente.

---

## ⌨️ Atalhos

| Atalho | Ação |
|---|---|
| `Ctrl+N` | Nova aba |
| `Ctrl+O` | Abrir arquivo |
| `Ctrl+S` | Salvar |
| `Ctrl+Shift+S` | Salvar como |
| `Ctrl+W` | Fechar aba |
| `Ctrl+F` / `Ctrl+H` | Buscar e substituir |
| `Ctrl+Z` / `Ctrl+Y` | Desfazer / refazer |

---

## 💾 Arquivos e dados

| Formato | Uso |
|---|---|
| `.anote` | Formato próprio (JSON). Guarda o texto **e** as cores e estilos |
| `.txt` | Texto simples, sem formatação |

Configurações e sessão ficam em `%APPDATA%\AdvancedNotes\`:
- `config.json`: preferências, fonte, tema e regras de automação
- `sessao.json`: notas abertas, para recuperar ao reabrir

Para restaurar tudo ao padrão, feche o app e apague essa pasta.

---

## ⚠️ Limitações conhecidas

- A formatação (negrito, cor etc.) é aplicada na **seleção**; ainda não há formatação "para o que vou digitar".
- Negrito e itálico no mesmo trecho: o último aplicado prevalece.
- A fonte e o tamanho valem para a nota inteira, para manter as linhas do papel alinhadas.
- Salvar em `.txt` perde as cores e estilos. Use `.anote` para mantê-los.
- Pensado para Windows; as fontes de caderno padrão são do Windows.

## 🗺️ Ideias para o futuro

- [ ] Minimizar para a bandeja do sistema
- [ ] Atalho global para mostrar e ocultar o app
- [ ] Exportar para PDF e suporte a `.rtf`
- [ ] Papel pontilhado
- [ ] Negrito e itálico combinados

Sugestões e pull requests são bem-vindos.

---

## 📂 Estrutura do projeto

```
AdvancedNotes/
├── AdvancedNotes.pyw   # o aplicativo (arquivo único)
├── Gerar_EXE.bat       # gera o .exe com PyInstaller
└── README.md
```

## 📄 Licença

Defina a licença do seu projeto (por exemplo, MIT) e adicione um arquivo `LICENSE` ao repositório.
