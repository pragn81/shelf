# Arquitectura de shelf

Cómo viaja un comando desde la línea de órdenes hasta el archivo de la
estantería (`~/.shelf.json` o `$SHELF_PATH`). Las referencias `archivo:línea`
corresponden al código en el momento de escribir este documento.

## De la línea de órdenes al archivo

```mermaid
flowchart TD
    A["python -m shelf COMMAND ...<br/>shelf/__main__.py:5"] --> B["main(argv)<br/>shelf/cli.py:25"]
    B --> C["build_parser()<br/>shelf/cli.py:12"]
    C --> D["commands.register_all(subparsers)<br/>shelf/commands/__init__.py:18-21"]
    D --> E["cada módulo de shelf/commands/ llama a register()<br/>y fija handler=run con set_defaults"]
    E --> F["parse_args(argv)<br/>shelf/cli.py:31"]
    F -->|uso inválido| X2["argparse imprime el uso<br/>y sale con código 2"]
    F --> G["args.handler(args, Store())<br/>shelf/cli.py:33"]
    G --> H["Store.__init__ → default_path()<br/>shelf/store.py:35-36, 28-31<br/>$SHELF_PATH o ~/.shelf.json"]
    H --> I{"¿Qué hace el comando?"}

    I -->|"solo lee: list, search, stats<br/>list_books.py:20 · search.py:22 · stats.py:35"| L["Store.load()<br/>shelf/store.py:38-42"]
    L -->|el archivo no existe| L0["lista vacía<br/>shelf/store.py:39-40"]
    L -->|existe| L1["json.loads + Book.from_dict<br/>shelf/store.py:41-42"]

    I -->|"escribe: add, start, finish<br/>add.py:19 · progress.py:24"| W["Store.add() / Store.move()<br/>shelf/store.py:52-59, 61-66"]
    W --> W1["Store.load()<br/>shelf/store.py:38-42"]
    W1 --> W2["Book.move_to(status)<br/>shelf/models.py:25-28"]
    W2 --> S["Store.save(books)<br/>shelf/store.py:44-50"]
    S --> S1["escribe shelf.json.tmp<br/>shelf/store.py:48-49"]
    S1 --> S2["tmp.replace(path): cambio atómico<br/>shelf/store.py:50"]
    S2 --> FILE[("archivo de la estantería")]
    L1 -.lee.- FILE

    G -->|ShelfError| ERR["'shelf: error: ...' en stderr<br/>código 1<br/>shelf/cli.py:34-36"]
    G -->|el handler devuelve 0| OK["código 0<br/>SystemExit en shelf/__main__.py:5"]
```

Puntos clave:

- **Registro automático.** `register_all` recorre los módulos de
  `shelf/commands/` en orden alfabético (`shelf/commands/__init__.py:19`), así
  que añadir un comando es añadir un archivo. Cada `register()` fija
  `handler=run` con `set_defaults`; por ejemplo, `shelf/commands/progress.py:20`.
- **Un solo punto de escritura.** Solo `Store.save` (`shelf/store.py:44-50`)
  escribe en disco, y solo lo llaman `Store.add` y `Store.move`. Los comandos
  `list`, `search` y `stats` se limitan a llamar a `Store.load`.
- **Escritura atómica.** `save` escribe primero `shelf.json.tmp` y después lo
  cambia por el archivo real con `replace` (`shelf/store.py:48-50`), de modo
  que una escritura interrumpida nunca deja el archivo a medias.
- **Errores.** Las subclases de `ShelfError` (`shelf/store.py:19`), como
  `BookNotFound` (`shelf/store.py:23`), se convierten en un mensaje y código 1
  en `shelf/cli.py:34-36`, sin traceback. Los errores de uso los gestiona
  argparse, que sale con código 2.

## Secuencia de `shelf finish ID`

```mermaid
sequenceDiagram
    actor U as Usuario
    participant M as shelf/__main__.py
    participant CLI as shelf/cli.py
    participant P as shelf/commands/progress.py
    participant S as shelf/store.py (Store)
    participant B as shelf/models.py (Book)
    participant F as Archivo de la estantería

    U->>M: python -m shelf finish 2
    M->>CLI: main() (__main__.py:5)
    CLI->>P: register(subparsers) vía register_all<br/>crea "start" y "finish" desde TRANSITIONS (progress.py:10-20)
    Note over CLI,P: "finish" fija handler=run, status="done", verb="Finished" (progress.py:20)
    CLI->>CLI: parse_args (cli.py:31): id=2 (type=int, progress.py:19)
    CLI->>S: Store() → default_path() (store.py:35-36, 28-31)
    CLI->>P: args.handler(args, store) (cli.py:33)
    P->>S: store.move(2, "done") (progress.py:24)
    S->>F: load(): read_text + json.loads (store.py:38-42)
    F-->>S: lista de registros
    S->>S: find(books, 2) (store.py:63, 69-73)
    alt no hay libro con ese id
        S-->>CLI: raise BookNotFound (store.py:73)
        CLI-->>U: "shelf: error: no book with id 2" en stderr, código 1 (cli.py:34-36)
    else el libro existe
        S->>B: book.move_to("done") (store.py:64)
        B->>B: status = "done", finished_at = now() en UTC (models.py:27-28, 11-13)
        S->>F: save(books): escribe .tmp y replace (store.py:65, 44-50)
        S-->>P: book (store.py:66)
        P-->>U: "Finished #2 [done] Kindred by ..." (progress.py:25)
        P-->>CLI: 0 (progress.py:26)
        CLI-->>M: 0 (cli.py:33)
        M-->>U: SystemExit(0) (__main__.py:5)
    end
```

Notas sobre `finish`:

- `start` y `finish` comparten el mismo `run` (`shelf/commands/progress.py:23-26`).
  Solo cambian el estado y el verbo, que vienen de `TRANSITIONS`
  (`shelf/commands/progress.py:10-13`).
- `Book.move_to` pone `finished_at` a la hora actual en UTC si el estado nuevo es
  `done`, y lo borra (`None`) para cualquier otro estado
  (`shelf/models.py:28`). Terminar dos veces el mismo libro sobrescribe la
  fecha.
- Un `id` que no es un número lo rechaza argparse con código 2, antes de leer el
  archivo (`shelf/commands/progress.py:19`).
