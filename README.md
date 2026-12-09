# News · lolol.party

A small, public, text-only RSS reader for World, Estonia, AI & Technology, Russia & Ukraine, and Southeast Asia. Original headlines and short feed excerpts link to the publishers. Times use Europe/Tallinn. No article images, AI rewriting, accounts, tracking, or database.

## Hosting

GitHub Actions collects feeds and publishes the static `site/` directory to GitHub Pages. Refreshes are scheduled **hourly at minute 23 UTC**, with a manual **Run workflow** trigger. This provides more recovery opportunities when GitHub delays or drops scheduled events. It is a best-effort schedule, not an hourly delivery guarantee; the displayed update time reports the actual last successful collection.

An open reader checks for a newer published edition every five minutes while visible and when returning to or focusing the tab, including page restoration. Requests time out after 15 seconds, including response-body loading, so a stalled connection cannot permanently block subsequent checks. Filters, search, and the number of loaded stories are preserved. Article times are the publishers' original dates, which can be earlier than the edition's last refresh. A temporary network error keeps the currently loaded edition available.

Each run starts from the current `main` branch. Saving refreshed data retries a failed GitHub push up to three times, with 5- and 10-second pauses. If all attempts fail, deployment stops and the last published edition stays available.

Each build attempt has a distinct Pages artifact name, passed to the deploy job through build outputs. Retrying just deployment uses that build's name; rerunning the whole workflow creates a new name. After Pages reports success, the workflow checks the custom domain against the built edition's SHA-256 digest and checks that the edition is recent and nonempty. This check retries briefly for CDN propagation; failure makes the workflow fail rather than reporting an unverified publication as successful.

### Refresh diagnosis and recovery

On 9 December 2026 the workflow was active and its latest collection and deployment both passed, but scheduled runs since the previous repair had gaps of roughly 8–18 hours. The public edition at 01:52 UTC was still served more than 13 hours later. The observed failure was missing/late schedule starts, not a stopped collector or a broken RSS parser. The earlier manual refresh on 3 December restored one edition without changing this dependency. GitHub does not expose a per-event explanation for the missing starts; a particular platform incident is not a proven cause. [GitHub documents that scheduled events may be delayed or dropped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

The hourly schedule mitigates this gap but still depends on GitHub's scheduler. The reader warns when its edition is more than four hours old, without claiming a refresh is currently running. If repeated long gaps continue, use an independently scheduled dispatcher with explicitly configured credentials/ownership; none is silently provisioned by this repair.

For an overdue edition:

1. Compare the public `data/news.json` `updated_at` and the page's Updated time with the latest Actions run. Inspect both **build** and **deploy**, not only the data commit.
2. Verify that **Refresh news and deploy** is active, then choose **Run workflow** on `main` to start a fresh run. Prefer this over rerunning a historical workflow whose artifact naming predates the repair.
3. Wait for collection, publication and **Verify the exact edition on the custom domain** to pass. Reload the reader and confirm newer stories and the disappearance of its stale-edition notice.
4. If collection fails, inspect source status without erasing cached reports. If publication fails, the previous public edition remains; inspect the specific failing step before retrying. Do not equate an enabled schedule with proof of future execution.

Local recovery checks (no live feed writes):

```sh
python -m unittest discover -s tests -p 'test_*.py'
node --test tests/*.test.cjs
python scripts/aggregate.py build
```

The unit checks cover stale/mismatched/empty publication rejection, bounded network retries and browser recovery after a stalled request or response body. Collector source selection, article calculations and filtering are unchanged by this operational repair.

Cloudflare is used only for the `news.lolol.party` DNS record. This project has no Cloudflare Worker, D1, R2, Pages build, billing integration, or connection to theye.news. The existing lolol.party gallery and forum are independent too.

## Collection and duplicates

`sources.json` lists only public publisher feeds. Each feed has a 12-second timeout and a 4 MiB download limit; six requests run concurrently. RSS 2.0, RSS/RDF, and Atom are supported. Broken feeds are independent, and their recent cached articles remain available. A refresh with no current successful source fails before replacing the previous data or deployment.

The initial collection verified 38 working feeds on 9 October 2026: World 9, Estonia 7, AI & Technology 12, and Russia & Ukraine 10. Pealinn and The Insider are disabled because their tested endpoints did not provide usable feeds. Publishers listed as predominantly paywalled in the project brief are excluded. AP and ISW are not included without a verified public feed.

Articles without usable dates are omitted. Original published dates are preferred; feed update dates are explicitly marked when publication is absent. Dates more than six hours in the future are rejected. Up to seven days are retained, with 150 items per source and 3,000 total. The two cryptocurrency feeds have smaller limits, and routine price predictions, presales, and promotional items are excluded.

Tracking parameters are removed from URLs. Identical URLs are consolidated. Identical meaningful headlines and very close variants within 18 hours can be grouped, keeping every original report accessible. Matching does not cross languages; different numbers, negations, or substantive wording keep reports separate. This deliberately favors preserving distinct developments and analyses over aggressive merging.

Source and category filters inspect all reports in a group. Search checks original headlines. The initial view contains 25 stories, with an explicit Load more control. `noindex` discourages search indexing; this remains a public website, not password protection.

## Southeast Asia

Added 10 English-language publications on 10 October 2026, with the largest source selection devoted to Thailand:

- Thailand: Bangkok Post, Khaosod English, Thai Enquirer, The Thaiger.
- Vietnam: VnExpress International, Viet Nam News (society feed).
- Cambodia: Cambodia Investment Review (business and economic reporting).
- Laos: The Laotian Times.
- Regional coverage: CNA (Asia feed, filtered to Southeast Asian countries, cities, ASEAN and the Mekong); The Irrawaddy (Myanmar).

Feed URLs and publisher websites are in `sources.json`. Khmer Times and The Phnom Penh Post worked locally but returned HTTP 403 from GitHub Actions, so they were replaced with an accessible Cambodian publication. Cambodia coverage is also provided by CNA and the Thai publications, particularly for cross-border developments. Only publisher feeds with recent, dated English-language articles were selected; Thai PBS World did not provide a usable feed, and Tuoi Tre News supplied no parseable publication dates in its tested feed. Headlines and excerpts remain in their original form. Feed availability is checked on every scheduled refresh.

## Local use

Use Python 3.13 or newer:

```sh
python -m venv .venv
# Activate .venv using your shell's normal command.
python -m pip install -r requirements.txt
python scripts/aggregate.py refresh
python -m http.server 4180 --directory site --bind 127.0.0.1
```

The repository contains only this project's non-sensitive source configuration and short public news records. Credentials are not required for collection and are never placed in the source or published site. GitHub's built-in workflow token is scoped through job permissions.

To configure a new repository, select GitHub Actions as the Pages source, enable the workflow, and set the custom domain to `news.lolol.party` before creating a DNS-only CNAME for `news` pointing to the account's `github.io` hostname. Enable HTTPS once GitHub has provisioned its certificate. Official instructions: [Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) and [custom domains](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).
