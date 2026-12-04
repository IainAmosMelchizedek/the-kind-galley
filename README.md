# The Kind Galley

Vegetarian recipes from Iain’s kitchen. The site adapts the Jekyll layouts and
recipe collection structure of [Chowdown](https://github.com/clarklab/chowdown)
by Clark Lab. Its upstream public-domain dedication is retained in
`UPSTREAM-LICENSE`. Iain's original recipes and site content are all rights
reserved.

## Local development

Install Ruby, Bundler, and Python 3, then from the repository root:

```sh
bundle install
python3 -m pip install -r requirements.txt
bundle exec ruby scripts/validate_recipes.rb
bundle exec jekyll build
bundle exec ruby scripts/verify_google.rb
python3 -m unittest discover -s tests -v
node --test tests/search.test.cjs
bundle exec jekyll serve --host 127.0.0.1 --port 4000 --disable-disk-cache
```

The local preview is at `http://127.0.0.1:4000/the-kind-galley/`. The build
uses the production origin and base path in `_config.yml`. Use one Markdown
file in `_recipes` per dish. Keep its explicit permalink unchanged when editing
or moving it between collections. The validator describes required fields and
rejects invalid collection names, duplicate permalinks, and missing photos.
The build generates WebP copies of photos in `_site/images/web/` (at most
1600 pixels wide and 400,000 bytes), leaving the source images unchanged.
Filenames include the original extension to avoid collisions.
The optional `notes` and `next_time` fields distinguish kitchen notes from
considered variations. Recipe yield is optional. The verification check pins
the original Google file and ensures the homepage verification tag remains.

## Publication

GitHub Pages must be enabled in repository Settings, Pages, with source
**GitHub Actions**. The production branch is `main`. The `Build and deploy`
workflow validates recipes, builds, runs checks, deploys to Pages, then
notifies IndexNow. Push a validated change directly:

```sh
git add _recipes/
git commit -m "Update recipe"
git push origin main
```

The workflow can also be retried with `gh workflow run deploy.yml --ref main`.
Its deployment and notification steps require repository Actions and Pages
permissions. The `indexnow-state` branch stores the last successful notification
state; do not remove it or change the published key file. A failed submission
leaves the previous state intact for a retry. The workflow summary lists
submitted URLs and response status.

## IndexNow

After deployment, the site compares the built HTML of each sitemap page with
the last successfully submitted version. It submits new and changed pages, and
also submits removed page URLs so search engines can learn that they are gone.
Unchanged pages are skipped. The previous state is updated only after IndexNow
accepts the submission.

Every page's stylesheet link includes a version derived from the stylesheet's
contents. Changing the stylesheet changes the link in every page, prompting
browsers to load the new styles and marking those pages as changed for IndexNow.
Changes to shared layouts and includes likewise notify each page whose built
HTML changes.

## Recipe issues

The repository owner can open an issue using **Save this to the galley**.
Complete its fields and confirm that the quantities and steps describe what
was actually cooked. The workflow treats the issue as data, not commands.
An incomplete issue receives specific questions and is held; edit the issue to
answer them, which triggers another attempt. The same issue always updates the
same recipe and permalink. Once deployed and reachable, the workflow replies with
the URL.
Only owner-authored issues and owner-triggered events are processed. Use
Indian-Inspired only when the kitchen notes support it. Optional photos must be
real files already in `images/` and have a description. Bot commits do not
trigger a push workflow; the issue workflow explicitly dispatches deployment of
the resulting production commit.

The workflow and Pages setup require a repository setting or credential that
permits Actions to write contents, issues, and Pages deployments.
