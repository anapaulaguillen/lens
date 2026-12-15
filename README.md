# Lens

Startup screening hub for the Partnerships & Emerging Technology team.

- **Live site:** https://anapaulaguillen.github.io/lens/
- **How it works:** enter the startup name and website and press **Start screening**. Lens sends the screening instructions in [`prompt.md`](prompt.md) to Claude (Opus 5.5 with web search and web fetch), checks the JSON record Claude returns and saves it. A record made elsewhere can still be added with **Paste a record**. The Partnership Team rates Rows 10 and 11 and clicks **Generate Final Brief** to get the final score (out of 100) and status (Stop, Hold or Advance).
- **Claude API key:** each user adds their own key under **Settings**. It is kept only in that browser and sent only to api.anthropic.com, never to this repository. Usage is billed to the key's Console account.
- **Changing the instructions:** edit [`prompt.md`](prompt.md). The next screening uses the new version.
- **Where data lives:** screenings and team ratings are stored in the browser that saved them (localStorage). Only the startup name, website and instructions are sent to Claude. Use **Back up all** / **Restore backup** to move or share them.

Scoring and status rules follow the Lens screening prompt: Part 1 (Rows 1 to 9) is out of 78, Part 2 (Rows 10 and 11) is out of 22.
