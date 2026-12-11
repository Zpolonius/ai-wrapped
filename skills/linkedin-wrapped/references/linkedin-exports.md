# LinkedIn's exports: what is in them and how the script reads them

## Data archive (zip, by email, up to 24 hours)

Settings & Privacy > Data privacy > Get a copy of your data. "Want something in particular?" is
faster than the full archive. The script reads these files and nothing else (matching names
case-insensitively anywhere in the zip or folder):

| File | Columns used | Becomes |
|---|---|---|
| `Shares.csv` | Date, ShareLink, ShareCommentary, SharedUrl, MediaUrl | posts per month/hour/weekday, weeks with a post, weekly streak, hashtags, frequent words, length, posts ending in a question, media/link share, hooks for top posts |
| `Comments.csv` | Date | comments given per month (the comment text is not copied) |
| `Reactions.csv` | Date, Type | reactions given, by type (LIKE, PRAISE = celebrate, EMPATHY = support, INTEREST = insightful, APPRECIATION = love, ENTERTAINMENT = funny) |
| `Connections.csv` | Connected On, Company | total connections, new connections per month, companies of new connections as counts. The file starts with a "Notes:" block; the script skips to the header line |
| `Invitations.csv` | Sent At, Direction | invitations sent and received in the year |

Never read: messages, contacts' email addresses, learning or job-application files.

Shares.csv holds the person's own posts and reposts with text; dates are UTC
(`2026-10-14 06:31:00`). `ShareCommentary` can span many lines inside quotes. Reposts without
own text have an empty commentary.

## Analytics export (.xlsx, instant)

https://www.linkedin.com/analytics/creator/content/ , choose "Past 365 days", Export. Sheets
(LinkedIn changes the layout now and then; the script finds tables by their header words):

| Sheet | What it holds |
|---|---|
| DISCOVERY | Impressions and Members reached for the period |
| ENGAGEMENT | One row per day: Date, Impressions, Engagements |
| TOP POSTS | Up to 50 posts, two tables side by side: Post URL, Post publish date, Engagements / Impressions |
| FOLLOWERS | "Total followers on <date>" and one row per day: Date, New followers |
| DEMOGRAPHICS | Top Demographics, Value, Percentage (job titles, locations, industries...) |

Dates in the sheets are text like `10/14/2026` (month first). Several exports can be passed at
once (`--analytics a.xlsx b.xlsx`), e.g. content and audience.

If the real export's layout differs from this and a number comes out empty, open the sheet with
openpyxl, print the first rows, and adjust `read_analytics` in the script rather than guessing.

## When something is missing

- Only the archive: no impressions, followers or top posts; the story is about rhythm, topics and
  community. Fine on its own.
- Only Analytics: no posting hour, weekday or hashtags; a short story of reach and top posts.
- Analytics shorter than the year: the script notes how many days it covers; put that in `src`.
