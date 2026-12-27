# アイドル クラファ記録

A Japanese catalogue of completed CAMPFIRE projects for heroines/imaginate and MAD’S iNK.

[Open the website](https://universallyleo.github.io/heroinesCrowdfund/) ·
[Open the GitHub repository](https://github.com/universallyleo/heroinesCrowdfund)

The website shows funding, rewards, goals and milestones. It supports desktop and mobile.
Funding, reward and achievement colors can be set separately for each agency.

## Update the project list

Do this on GitHub. Update each agency separately.

1. Open the [repository on GitHub](https://github.com/universallyleo/heroinesCrowdfund).
2. Click **Actions** at the top.
3. Click **Update scraped crowdfunding data** on the left.
4. Click **Run workflow** on the right.
5. Leave the branch as **main**. Under **更新する事務所**, choose **heroines** or **madsink**.
6. Leave **dry_run** and **full_scan** unchecked. Click the green **Run workflow** button.
7. Click the new run in the list. Wait for it to finish.
8. Check the result. If it has a red cross or warnings, copy the address of that page and send it to the AI agent.
9. If the data changed, GitHub updates the website. Check the website after the run finishes.

A green check can still come with warnings. Read the run's **Summary** for details.
For a trial that does not update the site, tick **dry_run** in step 6. To search every listing page, tick **full_scan**.

## Add goals and milestones to D1

D1 holds the milestones shown in **内訳**. The first update collects possible goals and milestones.
They need to be checked before they are saved to D1.
After review, you must run the same GitHub action a second time. It checks CAMPFIRE again,
then saves the reviewed milestones to D1 and updates the website if needed.
Saving the reviewed list on GitHub does not update D1 by itself.

1. Open a new AI agent thread in this project.
2. Send the agent this message:

   > Read AGENTS.md and docs/agent_handover.md. Follow the scraping and review instructions.
   > Read the reviewed milestone format in docs/catalogue-migration-history.md.
   > I will send you a GitHub update to review.

3. On GitHub, open the finished run from the project-list update above. Copy its address from your browser.
4. Send the agent the address and this message:

   > Review the new goals and milestones from this update: [paste the address here].
   > Ask me about anything uncertain and include the project link.
   > Save confirmed details to main. Tell me when they are ready.

5. Answer the agent's questions. Give it your decision when a project needs human review.
6. When the agent says the confirmed details are on **main**, run **Update scraped crowdfunding data**
   again on GitHub. Follow the steps under **Update the project list**. Choose the same agency and leave
   **dry_run** and **full_scan** unchecked.
7. Wait for a green check. Open the run's **Summary** and check for warnings.
   This second run saves the confirmed details to D1 and updates the website when needed.
8. Open an updated project on the website. Click **内訳** and check its milestones.

You start both GitHub runs. The agent reviews the milestones and prepares the confirmed details between runs.
If a run fails or reports warnings, send its page address to the agent.

If the agent cannot open the GitHub run, open the run's **Summary** page and scroll to **Artifacts**.
Download the file whose name starts with **scrape-report**. Give that downloaded file to the agent.
The file contains the collected project information for review.
The summary alone may not contain the milestone details. Give the agent the run address or the downloaded file too.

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

- [ ] Check the next complete project-list and D1 update on the live system.
- [ ] Check touch, keyboard and screen-reader use, plus remaining combinations of filters, sorting and pages.
- [ ] Collect and review the goals and milestones for the 13 newer HEROINES projects.
- [ ] Check initial page download size.

## Project documentation

- [Agent handover](docs/agent_handover.md) — project structure, data review, release and recovery.
- [Agent instructions](AGENTS.md) — design decisions, file map and development commands.
- [Table component guide](src/lib/ProjectDataTable.md) — component usage and agency colors.
- [Design specifications](docs/specs/) — catalogue, mobile layout and data architecture.
- [Migration history](docs/catalogue-migration-history.md) — the former roadmap and technical notes.
