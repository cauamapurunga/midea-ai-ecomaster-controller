# Ar Midea

<p align="center">
  <strong>O controle do seu ar-condicionado Midea, direto da bandeja do Windows.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHBhdGggZmlsbD0id2hpdGUiIGQ9Ik0xIDFoMTAuNTAwdjEwLjUwMEgxek0xMi41MDAgMUgyM3YxMC41MDBIMTIuNTAwek0xIDEyLjUwMGgxMC41MDBWMjNIMXpNMTIuNTAwIDEyLjUwMEgyM1YyM0gxMi41MDB6Ii8%2BPC9zdmc%2B" alt="Windows 10 e 11">
  <img src="https://img.shields.io/badge/JavaScript-ES2022-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript">
  <img src="https://img.shields.io/badge/HTML5-CSS3-E34F26?style=for-the-badge&logo=html5&logoColor=white" alt="HTML5 e CSS3">
</p>

<p align="center">
  <img src="docs/demo-compacto.gif" width="300" align="middle" alt="O widget no dia a dia: ligar, temperatura, modo e oscilação">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/demo-completo.gif" width="300" align="middle" alt="O widget com as funções extras: Turbo, cores e idiomas">
</p>

## Sobre o Projeto

O **Ar Midea** é um widget para Windows que controla o ar-condicionado pela rede local, sem abrir o app do celular. Ele fica como um ícone ao lado do relógio: um clique abre a janelinha de controle, no estilo do Windows 11, e outro clique fecha.

Feito e testado com um **Midea AI Ecomaster** (split inverter, só frio). Deve funcionar com outros modelos Midea do app SmartHome: os botões aparecem conforme o que cada aparelho informa suportar.

---

## Funcionalidades

-   **Controle completo**: liga/desliga, temperatura, modo (Auto, Frio, Secar, Ventilar) e velocidade do ventilador.
-   **Aleta**: oscilação e cinco alturas fixas.
-   **Funções do aparelho**: Modo AI (ECOMASTER), Turbo, Flash Cool, Brisa indireta, Purificador, limite de potência, visor e autolimpeza.
-   **Timer**: desliga o ar sozinho depois do tempo escolhido.
-   **Informações ao vivo**: temperatura ambiente, consumo em watts e avisos do aparelho.
-   **Cara de Windows**: segue o tema claro/escuro e a cor de destaque do sistema, ou a cor que você escolher para o widget e para o ícone.
-   **8 idiomas**: português, inglês, espanhol, francês, alemão, italiano, japonês e chinês.
-   **Sempre à mão**: mora na bandeja e pode iniciar junto com o Windows.

---

## Demonstrações

### **Cores**
<p align="center"><img src="docs/cores.png" width="320" alt="Seletor de cores com os campos #, RGB e HSL"></p>

### **Idiomas**
<p align="center"><img src="docs/idiomas.png" width="320" alt="Menu de idiomas"></p>

---

## Pilha Tecnológica

| Componente | Tecnologias Utilizadas |
| :--- | :--- |
| **App** | Python 3.11+, msmart-ng (protocolo local da Midea), pystray, pywebview, Pillow |
| **Interface** | HTML, CSS e JavaScript puros, ícones Lucide |

---

## Guia de Instalação e Execução

### Pré-requisitos

-   Windows 10 ou 11
-   [Python](https://www.python.org/downloads/) 3.11 ou mais novo, instalado com a opção **"Add python.exe to PATH"** marcada
-   O ar já cadastrado no app **SmartHome** da Midea, numa conta com e-mail e senha
-   PC e ar na mesma rede

### Instalação

1.  **Instale o app** (abra o PowerShell ou o Prompt de Comando):
    ```bash
    pip install git+https://github.com/cauamapurunga/midea-ai-ecomaster-controller.git
    ```

2.  **Ligue o app ao seu ar** (só na primeira vez):
    ```bash
    ar-midea setup
    ```
    Ele procura o ar na rede e pede o e-mail e a senha do SmartHome. A senha é usada uma única vez, para buscar a chave do seu aparelho, e **não fica guardada**.

3.  **Abra o app:**
    ```bash
    ar-midea
    ```
    O ícone aparece na bandeja, ao lado do relógio.

Para ter o atalho na Área de Trabalho, rode também `ar-midea shortcut`.

> **Prefere dois cliques?** Baixe o projeto (botão **Code → Download ZIP**), extraia e abra o `instalar.bat`. Ele faz esses mesmos passos sozinho e já cria o atalho.

### Uso

No dia a dia é só o atalho **Ar Midea**, ou marcar "Iniciar com o Windows" no menu do ícone. Clique no ícone abre e fecha o widget; botão direito abre o menu.

| Comando | O que faz |
| :--- | :--- |
| `ar-midea` | Abre o app na bandeja |
| `ar-midea setup` | Refaz a configuração (trocou de ar ou de roteador) |
| `ar-midea shortcut` | Cria o atalho na Área de Trabalho |
| `pip uninstall ar-midea` | Remove o app |

---

## Personalização

-   **Idioma**: inglês por padrão. Clique no botão de idioma ao lado do sininho para mudar o idioma do painel, da bandeja e da configuração.
-   **Cores**: abra as funções extras (seta no rodapé) e clique na paleta. Dá para usar a cor do Windows, uma das cores prontas ou qualquer outra, e separar a cor do widget da cor do ícone.
-   **Imagens**: para trocar a foto do aparelho ou o logo, coloque arquivos `unit-on`, `unit-off` e `logo` (`.png`, `.webp` ou `.svg`) em `%LOCALAPPDATA%\ArMidea\img`.
-   **Aletas laterais**: no AI Ecomaster elas são manuais, então os controles ficam escondidos. Se o seu aparelho tem motor nelas, coloque `"horizontal_vanes": true` em `%LOCALAPPDATA%\ArMidea\prefs.json`.

---

## Se algo der errado

| Problema | O que fazer |
| :--- | :--- |
| `pip` ou `ar-midea` "não é reconhecido" | O Python foi instalado sem "Add python.exe to PATH". Reinstale marcando essa opção, ou use `py -m pip install …` e `py -m ar_midea` |
| O ar não é encontrado | Comum com VPN ligada ou repetidor de Wi-Fi. A configuração pede o IP do ar, que aparece na lista de aparelhos do roteador |
| E-mail ou senha incorretos | Confira no app SmartHome. Quem entra pelo Google ou Apple precisa antes criar uma senha no app |
| "Esta conta não é a dona deste ar" | Entre com a conta em que o ar foi cadastrado |
| "O Windows protegeu o computador" ao abrir o `instalar.bat` | Aviso padrão para arquivos baixados: **Mais informações → Executar assim mesmo** |
| "Outro programa está usando a porta 8765" | Feche o programa indicado e abra o Ar Midea de novo |

---

## Segurança e Limitações

-   O app só escuta em `127.0.0.1`: nenhum outro aparelho da rede o alcança, e páginas abertas no navegador não conseguem mandar comandos.
-   A chave do ar fica em `%LOCALAPPDATA%\ArMidea\cred.json`. Não compartilhe esse arquivo.
-   O **timer** é feito pelo app: com o PC desligado ou suspenso na hora, o ar não desliga.
-   **Dormir**, **Siga-me**, **timer de ligar** e **controle de umidade** existem no controle remoto, mas o aparelho não os aceita pela rede.
-   O consumo em watts e a temperatura externa são estimativas do próprio aparelho.
-   O manual recomenda, no modo Frio, não deixar a aleta fixa nas duas posições mais baixas por muitas horas: pode juntar água e pingar.

---

## Desenvolvimento

```bash
git clone https://github.com/cauamapurunga/midea-ai-ecomaster-controller.git
cd midea-ai-ecomaster-controller
pip install -e .
python -m unittest discover -s tests
```

| Pasta | Conteúdo |
| :--- | :--- |
| `ar_midea/` | O app: `aircon.py` (comandos do ar), `pairing.py` (configuração), `server.py` (ponte entre o widget e o Python), `tray.py` (ícone e janela), `settings.py` e `store.py` (preferências), `i18n.py` (textos), `win32.py` e `wintheme.py` (integração com o Windows) |
| `ar_midea/web/` | A interface do widget: `index.html`, `style.css`, `app.js`, `i18n.js`, `colorpicker.js`, `icons.js` |
| `tests/` | Testes automáticos (não tocam na rede) |

---

## Créditos e Licença

-   [msmart-ng](https://github.com/mill1000/midea-msmart) (protocolo local da Midea), [pywebview](https://pywebview.flowrl.com/), [pystray](https://github.com/moses-palmer/pystray), [Pillow](https://python-pillow.org/) e ícones [Lucide](https://lucide.dev).
-   Código sob licença [MIT](LICENSE).

Projeto independente, sem vínculo com a Midea. "Midea", "SmartHome" e "AI Ecomaster", assim como as fotos do aparelho e o logo AI em `ar_midea/web/img`, pertencem aos seus respectivos donos e são usados só para identificar o produto compatível.
