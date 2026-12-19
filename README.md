# lazydancer

A minimal static site generator for blog posts and project portfolios.

## Features

- **Simple templating** - Single HTML template with `{{ content }}` and `{{page.title}}` placeholders
- **Frontmatter support** - Optional YAML frontmatter for post metadata
- **Auto-generated index** - Automatically creates sorted post listings from metadata
- **Draft support** - Build with or without draft posts
- **Clean URLs** - Each post gets its own directory with `index.html`

## Usage

### Basic build

```bash
python lazydancer.py
```

### Include draft posts

```bash
python lazydancer.py --drafts
```

### Get help

```bash
python lazydancer.py --help
```

## Directory Structure

```
.
├── posts/              # Published posts
│   └── post-name/
│       └── index.html
├── drafts/             # Draft posts (optional, git ignored)
│   └── draft-name/
│       └── index.html
├── docs/               # Generated site (committed for GitHub Pages)
├── template.html       # Page template
├── style.css           # Site stylesheet
├── favicon.ico         # Site icon
├── forest.svg          # Page backdrop (drawn by forest.py)
├── forest.py           # Redraws forest.svg; change SEED for a different wood
├── haul_map.py         # Draws posts/haul/route-map.svg from haul's EVE map data
├── idk_optimizer.py    # Draws posts/idk/optimizer.svg, a chest before and after idk's optimizer
├── parsley_list.py     # Draws posts/parsley-for-style/shopping-list.svg from the app's database
├── pricebook_rings.py  # Draws posts/pricebook-asmp/rings.svg, shop signs as broken rings over a week
├── altitude_stack.py   # Draws posts/altitude/stack.svg, Altitude's Redux loop inside Electron
├── rocket_network.py   # Draws posts/rocket-or-tower/network*.svg, the CN and Eiffel Towers through ResNet34
├── arrows_ticks.py     # Draws posts/arrows/xor-ticks.svg, an arrow XOR gate settling tick by tick
├── studio_calls.py     # Draws posts/studio/call-tree.svg, Studio's Haskell call tree
├── pictotxt_match.py   # Draws posts/pictures-to-text/match.svg, finch cells and the characters chosen for them
├── vggnet_fan.py       # Draws posts/vggnet/fan.svg, the VGG layers as a fan out to CIFAR-10's classes
├── logo_paths.py       # Draws posts/idk-logo-animation/paths.svg, each logo block's route into place
├── pathfinding_search.py # Draws posts/pathfinding/search.svg, four searches on the same board
├── transistor_lattice.py # Draws posts/making-a-transistor/lattice.svg, a MOSFET as a doped lattice
├── aoc2018_metal.py    # Draws posts/advent-of-code-2018/metal.svg, Day 19 as Elfcode, C and x86-64
├── aoc2019_intcode.py  # Draws posts/advent-of-code-2019/intcode.svg, Intcode memory rings and jumps
├── aoc2020_silhouettes.py # Draws posts/advent-of-code-2020/silhouettes.svg, Rust and Python code shapes
├── aoc2021_shader.py   # Draws posts/advent-of-code-2021/shader.svg, the Day 1 shader's parallel lanes
├── aoc2024_stopwatches.py # Draws posts/advent-of-code-2024/stopwatches.svg, the solve times as dials
├── aoc2025_pipes.py    # Draws posts/advent-of-code-2025/pipes.svg, the Gleam pipelines and their tests
├── aoc2026_circuit.py  # Draws posts/nn-aoc-26/circuit.svg, the day 1 residual network as a circuit
├── mapcolour_graphs.py # Draws posts/map-colouring/county-graphs.svg, two colourings of the county graph
├── raytracer_paths.py  # Draws posts/simulating-light/paths.svg, camera rays bouncing through the scene
└── lazydancer.py       # Build script
```

## Post Format

Posts can include optional YAML frontmatter for metadata:

```html
---
title: My Post Title
date: 2025-02-01
description: A brief description of the post
type: project
---

<h1>My Post Title</h1>
<p>Post content here...</p>
```

### Frontmatter Fields

- `title` - Post title (defaults to directory name with title case)
- `date` - Publication date in `YYYY-MM-DD` or `YYYY-MM` format (defaults to current date)
- `description` - Short description (defaults to extracted first paragraph)
- `type` - `project` or `note` (defaults to `note`); projects get a dot on the homepage
- `order` - No longer used; the homepage sorts everything by date

### Without Frontmatter

Posts without frontmatter work fine:

```html
<h1>My Post Title</h1>
<p>Post content here...</p>
```

Metadata will be auto-generated:
- Title: derived from directory name
- Date: current date
- Description: extracted from first paragraph

## Template System

### template.html

The main page template uses two placeholders:

- `{{page.title}}` - Replaced with the page title
- `{{ content }}` - Replaced with post/page content

Example:

```html
<!DOCTYPE html>
<html>
<head>
  <title>{{page.title}}</title>
  <link rel="stylesheet" href="/style.css">
</head>
<body>
  {{ content }}
</body>
</html>
```

The homepage lists projects and notes together, newest first, each with its year and month. Projects are marked with a small dot that shows "Project" on hover.

## Build Process

1. Cleans the `docs/` directory, except the built apps in `APPS`
2. Copies posts (and drafts if `--drafts` is used) to `docs/`
3. Parses frontmatter from each post
4. Wraps each post with `template.html`
5. Copies static assets (favicon.ico, CNAME, style.css, finch_128.png, forest.svg)
6. Auto-generates `index.html` with every post in one list, newest first

### Built apps

Some folders in `docs/` are apps built in their own repositories and copied in
as they are, not posts: `APPS` in `lazydancer.py` lists them (title, date,
description), a rebuild leaves their folders alone, and the home page lists
them with the posts. `docs/money-csv/` is money.csv (pucula.com/money-csv/),
published from the private `1f4ca` repository by its `docs/RELEASE.md`.

## Error Handling

The script handles common errors gracefully:

- Missing template files
- Invalid frontmatter
- Missing post files
- Invalid date formats

Warnings are printed to stderr, critical errors exit with status 1.

## Example Workflow

### Create a new post

1. Create a new directory in `posts/`:
   ```bash
   mkdir posts/my-new-post
   ```

2. Create `index.html` with frontmatter:
   ```html
   ---
   title: My New Post
   date: 2025-10-01
   description: This is my new post about something cool
   type: note
   ---

   <h1>My New Post</h1>
   <p>Content goes here...</p>
   ```

3. Build the site:
   ```bash
   python lazydancer.py
   ```

4. View in `docs/`:
   - `docs/my-new-post/index.html` - Your post
   - `docs/index.html` - Updated homepage with new post listed

### Work on a draft

1. Create draft in `drafts/`:
   ```bash
   mkdir drafts/work-in-progress
   echo "<h1>WIP</h1>" > drafts/work-in-progress/index.html
   ```

2. Build with drafts:
   ```bash
   python lazydancer.py --drafts
   ```

3. When ready to publish, move to `posts/`:
   ```bash
   mv drafts/work-in-progress posts/
   ```

## License

MIT
