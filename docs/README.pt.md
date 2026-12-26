# AMTU (Apple Music Tag Updater)

[Version en français](../README.md) | [English version](README.en.md) | [Versione italiana](README.it.md) | [Versión española](README.es.md) | [Versão em português](README.pt.md) | [Deutsch Version](README.de.md)

O AMTU é uma ferramenta gráfica em Python que atualiza as etiquetas de ficheiros MP3 a partir de várias fontes musicais (MusicBrainz, Discogs, iTunes) para organizar melhor a sua biblioteca do Apple Music.

⚠️ **Importante**: a ferramenta destina-se apenas a ficheiros MP3 que possua legalmente (comprados ou descarregados). Não funciona com faixas em streaming ou por subscrição. Escreve diretamente nos ficheiros: experimente primeiro numa cópia.

## 🌟 Funcionalidades principais

- Editora (campo Compositor), número de catálogo (Agrupamento), género e artista do álbum
- Retira o sufixo «- Single» dos nomes dos álbuns
- Opção para manter os campos já preenchidos; as suas regras de géneros continuam a ter prioridade
- Pesquisa no MusicBrainz, Discogs e iTunes, agrupada por álbum/EP
- Links de pesquisa no Beatport e Spotify para verificar ou completar à mão
- Vistas com barra lateral e de tabela, tema claro ou escuro, arrastar e largar
- Registos e exportação CSV

## 🌍 Idiomas

Francês, inglês, italiano, espanhol, português e alemão. Escolha no topo da janela (FR, PT…): a interface e o guia integrado mudam de imediato e a escolha é guardada.

## 🔧 Requisitos

- Python 3.12 (versão testada), em macOS
- As seguintes bibliotecas Python:
  - pywebview
  - mutagen
  - python3-discogs-client
  - musicbrainzngs
  - requests

## 📦 Instalação e configuração das API

1. Clone o repositório:
```bash
git clone https://github.com/D0D3/AMTU.git
cd AMTU
```

2. Instale as dependências:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. API:

- **MusicBrainz**: sem configuração (ativo por predefinição)
- **iTunes Search**: gratuito, sem chave; a editora vem da menção ℗ e é usada quando o MusicBrainz e o Discogs não encontram nada. O género nunca é usado.
- **Discogs** [(criar um token)](https://www.discogs.com/settings/developers): crie uma conta, abra as definições de programador e gere um token pessoal.
- **Beatport** e **Spotify**: as suas API não são usadas; são apenas propostos links de pesquisa.

4. Introduza as chaves na aplicação em **Definições API** (inclui teste de ligação). São guardadas em `config/settings.json`, legível só por si. Os antigos `api_keys.json` e `set_api_config.json` são importados no primeiro arranque.

## 🚀 Utilização

O botão **?** abre um guia na língua escolhida.

1. Inicie o programa:
```bash
python main.py
```

2. Na janela:

   - Clique num serviço para o ativar ou desativar (verde = ativo, laranja = problema, vermelho = desativado); ↻ volta a ligar. Para o Discogs, introduza o token e ative o serviço
   - Clique em **Procurar** ou largue uma pasta
   - Deixe marcada a opção «Não alterar campos já preenchidos» para completar apenas os vazios
   - Clique em **Iniciar processamento** (em baixo à direita); «Mostrar registo» abre o registo
   - Os dois ícones alternam entre barra lateral e tabela; ☾ / ☀ muda o tema
   - Clique no título de uma coluna para ordenar. Faça duplo clique numa célula para a alterar e depois em «Guardar alterações»: o valor é escrito em todos os ficheiros do álbum.

As pesquisas são guardadas em `config/cache.json` (90 dias, 3 dias para os «não encontrados»). Elimine o ficheiro para pesquisar tudo de novo.

### Ícone no macOS
```bash
./tools/installer_app.sh
```
Cria `AMTU.app` em `~/Applications`: abra-a pelo Spotlight ou Launchpad e arraste-a para a Dock. Fica ligada à pasta do projeto; volte a executar o script se a mover.

## 📝 Registos e relatórios

- `error_log.csv`: erros
- `not_found_log.csv`: ficheiros não encontrados
- **Exportar registos** escreve um registo com data e hora na pasta `logs/`

## ⚙️ Regras de géneros

Clique em **Editar Géneros**, escolha o separador Géneros, Editoras ou Artistas, adicione, altere ou elimine regras e guarde. Estas regras prevalecem sobre qualquer outro género.

## 📁 Ficheiros de configuração

- `config/settings.json`: definições e chaves API
- `config/cache.json`: cache de pesquisas
- `i18n/`: traduções
- `config/genre_mappings.json`: regras de géneros
  ```json
  {
    "genres": { "dnb": "Drum & Bass", "jungle": "Drum & Bass" },
    "labels": { "hospital records": "Drum & Bass" },
    "artists": { "netsky": "Drum & Bass" }
  }
  ```

## 🔨 Para programadores

`main.py` (arranque), `src/web/` (interface), `src/services/` (MusicBrainz, Discogs, iTunes), `src/processor.py` (análise e pesquisa), `src/tagging.py` (ID3), `src/matching.py`, `src/cache.py`, `src/settings.py`, `src/genre_manager.py`, `src/models.py`. Testes:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## 🤝 Contribuir

Os contributos são bem-vindos: faça um fork, crie um ramo, faça commit, push e abra um pull request.

## 📄 Licença

Licença MIT. Consulte [LICENSE](../LICENSE).
