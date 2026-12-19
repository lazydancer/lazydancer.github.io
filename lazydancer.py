import os
import sys
import re
import shutil
import argparse
from glob import glob
from datetime import datetime
from collections import namedtuple

Post = namedtuple('Post', ['title', 'url', 'date', 'description', 'kind', 'order'])

# Built apps published straight into docs/ from their own repositories. A
# rebuild keeps their folders instead of deleting them, and the home page lists
# them with the posts. They are not posts: in posts/ they would be wrapped in
# the template. money.csv is pucula.com/money-csv/, built in the private 1f4ca
# repository (its docs/RELEASE.md publishes it here).
APPS = [
	Post('money.csv', 'money-csv', datetime(2026, 12, 19),
	     'Personal finance in one plain-text CSV file you own', 'project', sys.maxsize),
]
KEEP = {app.url for app in APPS}


def parse_frontmatter(content):
	"""Extract YAML frontmatter from content if present"""
	frontmatter_pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
	match = re.match(frontmatter_pattern, content, re.DOTALL)

	if not match:
		return {}, content

	frontmatter_text = match.group(1)
	body = match.group(2)

	# Simple YAML parser for common fields
	metadata = {}
	for line in frontmatter_text.split('\n'):
		if ':' in line:
			key, value = line.split(':', 1)
			metadata[key.strip()] = value.strip().strip('"\'')

	return metadata, body


def extract_description(html_content, max_length=100):
	"""Extract first paragraph as description"""
	# Remove script tags
	html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL)
	# Remove HTML tags
	text = re.sub(r'<[^>]+>', '', html_content)
	# Get first meaningful text
	text = text.strip()
	if len(text) > max_length:
		text = text[:max_length].rsplit(' ', 1)[0] + '...'
	return text if text else 'No description'


def template(title, content):
	"""Generate HTML by inserting content into template.html"""
	try:
		with open('template.html') as f:
			template_lines = f.readlines()
	except FileNotFoundError:
		print("Error: template.html not found", file=sys.stderr)
		sys.exit(1)

	try:
		chop = [x.strip() for x in template_lines].index('{{ content }}')
	except ValueError:
		print("Error: '{{ content }}' placeholder not found in template.html", file=sys.stderr)
		sys.exit(1)

	template_parts = [''.join(template_lines[:chop]), ''.join(template_lines[chop+1:])]
	template_parts[0] = template_parts[0].replace('{{page.title}}', title)

	return template_parts[0] + content + template_parts[1]


def write_post(title, url, post_content):
	"""Write a post's HTML to the docs directory"""
	content = template(title, post_content)

	try:
		with open('docs/' + url + '/index.html', 'w') as f:
			f.write(content)
	except IOError as e:
		print(f"Error writing post {url}: {e}", file=sys.stderr)
		sys.exit(1)

def copytree(src, dst):
    """Recursively copy *src* directory into *dst*.

    Existing directories are merged instead of raising an error.
    """
    for item in os.listdir(src):
        s = os.path.join(src, item)
        d = os.path.join(dst, item)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
        else:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)


def generate_index_html(posts):
	"""Generate index.html content from post metadata: projects and notes in one list, newest first"""
	items = []
	for post in sorted(posts, key=lambda post: post.date, reverse=True):
		date_str = post.date.strftime('%Y‑%m')
		marker = ('<span class="kind" title="Project"><span class="visually-hidden">Project:</span></span>'
		          if post.kind == 'project' else '<span class="kind"></span>')
		items.append(
			f'''                <li>
                    <a class="item-link {post.kind}" href="/{post.url}">
                        <span class="date">{date_str}</span>
                        {marker}
                        <span class="title">{post.title}</span>
                        <span class="description">{post.description}</span>
                    </a>
                </li>'''
		)

	# Generate the index content (will be wrapped by template.html)
	return f'''<div class="container">
            <h1>Hi, I'm James Pucula</h1>

            <!-- ABOUT -->
            <section class="about">
                <p>
                    Software engineer in the energy sector. I work on mathematical
                    modelling, simulation, and optimisation, then build tools to
                    explore the results.
                </p>
            </section>

            <section class="home-section" aria-label="Projects and notes">
                <ul class="item-list">
{chr(10).join(items)}
                </ul>
            </section>

            <div class="home-links">
                <a class="github-link" href="https://github.com/lazydancer" rel="me" aria-label="James Pucula on GitHub">
                    <svg aria-hidden="true" viewBox="0 0 16 16">
                        <path fill-rule="evenodd" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38C13.71 14.53 16 11.54 16 8c0-4.42-3.58-8-8-8z"></path>
                    </svg>
                </a>
            </div>
        </div>'''


def main(incl_drafts=False):
	"""Build the static site from posts and templates"""
	# Clean docs directory, all but the built apps in KEEP
	if os.path.isdir('docs'):
		for name in os.listdir('docs'):
			if name in KEEP:
				continue
			path = os.path.join('docs', name)
			if os.path.isdir(path) and not os.path.islink(path):
				shutil.rmtree(path)
			else:
				os.remove(path)

	# Process posts
	paths = glob('posts/*')
	if not paths:
		print("Warning: No posts found in posts/", file=sys.stderr)

	try:
		copytree('posts', 'docs')
	except FileNotFoundError:
		print("Error: posts/ directory not found", file=sys.stderr)
		sys.exit(1)

	# Include drafts if requested
	if incl_drafts:
		draft_paths = glob('drafts/*')
		if draft_paths:
			paths += draft_paths
			copytree('drafts', 'docs')

	# Collect post metadata and generate HTML
	posts = []
	for post_path in paths:
		url = os.path.basename(post_path)

		try:
			with open(post_path + '/index.html', 'r') as f:
				post_content = f.read()
		except FileNotFoundError:
			print(f"Warning: {post_path}/index.html not found, skipping", file=sys.stderr)
			continue

		# Parse frontmatter if present
		metadata, body = parse_frontmatter(post_content)

		# Extract metadata with fallbacks
		title = metadata.get('title', url.replace('-', ' ').title())
		date_str = metadata.get('date', datetime.now().strftime('%Y-%m-%d'))
		description = metadata.get('description', extract_description(body))
		kind = metadata.get('type', 'note').lower()
		if kind not in ('project', 'note'):
			print(f"Warning: Invalid type for {url}, treating it as a note", file=sys.stderr)
			kind = 'note'

		order = sys.maxsize
		if kind == 'project':
			try:
				order = int(metadata['order'])
			except (KeyError, ValueError):
				print(f"Warning: Invalid or missing project order for {url}, placing it last", file=sys.stderr)

		# Parse date
		try:
			date = datetime.strptime(date_str, '%Y-%m-%d')
		except ValueError:
			try:
				date = datetime.strptime(date_str, '%Y-%m')
			except ValueError:
				print(f"Warning: Invalid date format for {url}, using current date", file=sys.stderr)
				date = datetime.now()

		posts.append(Post(title, url, date, description, kind, order))
		write_post(title, url, body)

	# The built apps join the posts on the home page
	posts += APPS

	# Copy static assets
	assets = ['favicon.ico', 'CNAME', 'style.css', 'finch_128.png', 'forest.svg']
	for asset in assets:
		try:
			shutil.copy2(asset, f'docs/{asset}')
		except FileNotFoundError:
			print(f"Warning: {asset} not found, skipping", file=sys.stderr)

	# Generate home page
	if posts:
		index_content = generate_index_html(posts)
		index_html = template('Home', index_content)
		with open('docs/index.html', 'w') as f:
			f.write(index_html)
	else:
		print("Warning: No posts found, skipping index.html generation", file=sys.stderr)

	print(f"✓ Site built successfully to docs/ ({len(paths)} posts processed)")


if __name__ == '__main__':
	parser = argparse.ArgumentParser(description='Build static site from posts and templates')
	parser.add_argument('--drafts', action='store_true', help='Include draft posts in build')
	args = parser.parse_args()

	main(incl_drafts=args.drafts)
