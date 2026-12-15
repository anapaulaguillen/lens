# Lens

Startup screening hub for the Partnerships & Emerging Technology team.

- **Live site:** https://anapaulaguillen.github.io/lens/
- **How it works:** run the Lens screening prompt in Claude to get a one-line JSON record, then open Lens, click **+ Add screening**, paste the record and click **Save to hub**. The Partnership Team rates Rows 10 and 11 and clicks **Generate Final Brief** to get the final score (out of 100) and status (Stop, Hold or Advance).
- **Where data lives:** screenings and team ratings are stored in the browser that saved them (localStorage). Nothing is sent to a server or to this repository. Use **Back up all** / **Restore backup** to move or share them.

Scoring and status rules follow the Lens screening prompt: Part 1 (Rows 1 to 9) is out of 78, Part 2 (Rows 10 and 11) is out of 22.
