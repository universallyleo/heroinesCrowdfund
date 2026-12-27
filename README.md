# アイドル クラファ記録

A Japanese catalogue of completed CAMPFIRE projects for heroines/imaginate and MAD’S iNK.

[Open the website](https://universallyleo.github.io/heroinesCrowdfund/) ·
[Open the GitHub repository](https://github.com/universallyleo/heroinesCrowdfund)

The website shows funding, rewards, goals and milestones. It supports desktop and mobile.
Funding, reward and achievement colors can be set separately for each agency.

## Update the project list

Update one agency at a time:

1. Open [Update scraped crowdfunding data](https://github.com/universallyleo/heroinesCrowdfund/actions/workflows/update-data.yml) on GitHub.

2. Click **Run workflow**. Select `main` and the agency (`heroines` or `madsink`).

3. Leave `dry_run` and `full_scan` unchecked. Click **Run workflow**.

4. Open the new workflow run. Check its **Summary**, even if it has a green check: warnings can mean
   some projects were not updated. If there are errors or warnings, send the run's address to the agent.

Select `dry_run` to check without publishing. Select `full_scan` to search every listing page.

## Add goals and milestones to D1

D1 stores the milestones shown in **内訳**. The project-list update extracts milestone candidates;
they must be reviewed before publication. Choose either procedure below.

### AI-assisted procedure

The scraper extracts candidates. AI compares them with CAMPFIRE and checks unusual amounts,
duplicate thresholds and notes.

1. Complete **Update the project list** above. Copy the GitHub workflow run address.

2. Open an AI agent thread in this project and send:

   > Use $update-crowdfund-milestones for this update: [paste the GitHub run address].

3. Answer the agent's questions. If it cannot access the workflow run, download the `scrape-report`
   artifact from the run's **Summary** and give it to the agent.

4. The agent saves the reviewed milestones to `main` and runs **Update scraped crowdfunding data**
   again for the same agency. That workflow checks CAMPFIRE again, backs up D1 and saves the milestones.
   The agent will report any problem. Saving the file alone does not update D1.

5. Once the workflow succeeds, open the updated project on the website and check **内訳**.

### Manual procedure without AI

1. Complete **Update the project list** above.

2. Download `scrape-report` from the GitHub workflow run's **Summary**. Extract the ZIP and open
   `run_report.json` and `candidate_milestones.json`.

3. Compare each milestone with the CAMPFIRE page. Check amounts, Japanese text and notes.
   Join different descriptions at the same amount with ` + `. Leave uncertain projects out.

4. Use the organizer's closing amount for extra funds as the final goal. If there is none, use the
   highest listed achievement. Do not use CAMPFIRE's 100% target. The closing sentence is not a milestone.

5. On GitHub `main`, create or edit `scrape_data/reviewed-milestones/<agency>.json`.
   Preserve pending reviews and remove outdated entries.

6. Add the reviewed projects. Use the number from each CAMPFIRE URL as `projectId`. Enter amounts in
   thousand yen: ¥1,000,000 is `1000`. List milestones in increasing amount order.

   Example:

   ```json
   {
     "schemaVersion": 1,
     "agencyId": "madsink",
     "projects": [
       {
         "projectId": "123456",
         "reviewed": true,
         "finalGoalThousandYen": 1000,
         "milestones": [
           { "amountThousandYen": 100, "unlock": "開催決定" },
           { "amountThousandYen": 1000, "unlock": "衣装制作" }
         ]
       }
     ]
   }
   ```

7. Check the IDs, amounts, text and JSON syntax. Record corrections and source wording as described in
   the [handover](docs/agent_handover.md#scraping-and-reviewing). Commit the files to `main`.

8. Run [Update scraped crowdfunding data](https://github.com/universallyleo/heroinesCrowdfund/actions/workflows/update-data.yml)
   for the same agency. Select `main` and leave `dry_run` and `full_scan` unchecked.

9. Check the workflow run's **Summary** for failures or warnings. Then open each updated project on
   the website and check **内訳**.

## Develop locally

Install [Bun](https://bun.sh/) and Python. Run these commands in the project folder:

```sh
bun install
bun run dev
```

Use the local address printed in the terminal. For checks, run:

```sh
bun test
bun run check
bun run build
python -m unittest discover -s scrape_data -p 'test_*.py' -v
```

The Python scripts need `requests` and `beautifulsoup4`.

## How the data is stored

Each agency has a project list in the repository. Reviewed milestones are stored in Cloudflare D1.
The GitHub Pages build copies the reviewed milestones into files for the website.
The website loads a project's milestone file when someone opens **内訳**.

## Remaining work

- [ ] Check touch, keyboard and screen-reader use, plus remaining combinations of filters, sorting and pages.
- [ ] Check initial page download size.

## Project documentation

- [Agent handover](docs/agent_handover.md) — project structure, data review, release and recovery.
- [Agent instructions](AGENTS.md) — design decisions, file map and development commands.
- [Table component guide](src/lib/ProjectDataTable.md) — component usage and agency colors.
- [Design specifications](docs/specs/) — catalogue, mobile layout and data architecture.
- [Migration history](docs/catalogue-migration-history.md) — the former roadmap and technical notes.
