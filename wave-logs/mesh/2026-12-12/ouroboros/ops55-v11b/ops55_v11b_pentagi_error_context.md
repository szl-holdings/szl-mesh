# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: flows/live-panels.spec.ts >> live panels >> every streamed panel picks up its own frame
- Location: e2e/specs/flows/live-panels.spec.ts:27:5

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByText('E2E Task Alpha (revised)')
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" with timeout 5000ms
  - waiting for getByText('E2E Task Alpha (revised)')

```

```yaml
- region "Notifications alt+T"
- list:
  - listitem:
    - button "PentAGI e2e. Update checks are disabled in the server configuration.":
      - img
      - text: PentAGI e2e
- list:
  - listitem:
    - link "Dashboard":
      - /url: /dashboard
  - listitem:
    - link "Flows":
      - /url: /flows
    - link "New flow":
      - /url: /flows/new
  - listitem:
    - link "Templates":
      - /url: /templates
    - link "New template":
      - /url: /templates/new
  - listitem:
    - link "Resources":
      - /url: /resources
    - button "Upload file"
  - listitem:
    - link "Knowledges":
      - /url: /knowledges
    - link "New knowledge":
      - /url: /knowledges/new
- text: Recent Flows
- list:
  - listitem:
    - link "5 E2E Alpha":
      - /url: /flows/5
    - button "Toggle favorite"
  - listitem:
    - link "6 E2E Beta":
      - /url: /flows/6
    - button "Toggle favorite"
- list:
  - listitem:
    - link "Settings":
      - /url: /settings
  - listitem:
    - button "admin admin@pentagi.com"
- button "Toggle Sidebar"
- main:
  - button "Toggle Sidebar"
  - navigation "breadcrumb":
    - list:
      - listitem:
        - img
        - img "Custom"
        - link "E2E Alpha" [disabled]
  - button "Report"
  - button "Previous" [disabled]
  - button "Open flows list, position 1/2": 1/2
  - button "Next"
  - button "Toggle favorite"
  - button "Flow actions"
  - tablist:
    - tab "Automation"
    - tab "Assistant" [selected]
    - tab "Dashboard"
  - tabpanel "Assistant":
    - button "Select assistant New": New
    - group:
      - group
      - textbox "Search messages..."
    - text: New assistant Type a message below to create a new assistant...
    - group:
      - textbox "Type a message to create a new assistant..."
      - group:
        - button "Select Provider"
        - switch "Use Agents"
        - text: Use Agents
        - button "Templates and resources"
        - button "Submit" [disabled]
  - separator
  - tablist:
    - tab "Terminal"
    - tab "Tasks" [selected]
    - tab "Agents"
    - tab "Searches"
    - tab "Vector Store"
    - tab "Files"
    - tab "Screenshots"
  - tabpanel "Tasks":
    - group:
      - group
      - textbox "Search tasks and subtasks..."
    - img "Finished"
    - paragraph: E2E Task Alpha
    - progressbar
    - text: 100% completed (1 of 1) Show details
    - img "Finished"
    - paragraph: E2E Subtask Scan
    - text: Show details
    - img "Running"
    - paragraph: E2E Streamed Task
    - text: Waiting for subtasks to be created...
```

# Test source

```ts
  1   | import { expect, test } from '../../fixtures/test.ts';
  2   | import { expectCleanPage } from '../../helpers/errors.ts';
  3   | import { MESSAGE_ID_SELECTOR } from '../../helpers/subscriptions.ts';
  4   | import { readTerminalBuffer } from '../../helpers/terminal.ts';
  5   | import {
  6   |     livePanelsCassette,
  7   |     makeMessage,
  8   |     STREAMED,
  9   |     STREAMED_FILE_SIZE_RENDERED,
  10  |     STREAMED_SCREENSHOT_NAME,
  11  |     STREAMED_SCREENSHOT_URL,
  12  |     TABS_FILE_NAME,
  13  |     TABS_SCREENSHOT_NEWER_URL,
  14  |     TABS_SCREENSHOT_NEWEST_URL,
  15  |     TABS_SCREENSHOT_URL,
  16  |     VARIED_MESSAGES,
  17  |     variedMessagesCassette,
  18  | } from '../../mocks/cassettes/flows.ts';
  19  | 
  20  | const REVISED_ANSWER = 'Revised plan after the retry';
  21  | 
  22  | test.describe('live panels', { tag: '@flows' }, () => {
  23  |     test.use({ cassette: livePanelsCassette() });
  24  | 
  25  |     // Each panel below is fed by a subscription and nothing else: the seeded query answers hold
  26  |     // none of these strings, so a frame wired to the wrong cache field leaves its panel stale.
  27  |     test('every streamed panel picks up its own frame', async ({ page, pageErrorLog }) => {
  28  |         await page.goto('/flows/5');
  29  |         await expect(page.locator('header').getByRole('button', { name: 'Toggle favorite' })).toBeEnabled();
  30  | 
  31  |         await page.getByRole('tab', { name: 'Tasks' }).click();
  32  |         await expect(page.getByText(STREAMED.task)).toBeVisible();
> 33  |         await expect(page.getByText(STREAMED.taskRetitled)).toBeVisible();
      |                                                             ^ Error: expect(locator).toBeVisible() failed
  34  | 
  35  |         await page.getByRole('tab', { name: 'Agents' }).click();
  36  |         await expect(page.getByText(STREAMED.agent)).toBeVisible();
  37  | 
  38  |         await page.getByRole('tab', { name: 'Searches' }).click();
  39  |         await expect(page.getByText(STREAMED.search)).toBeVisible();
  40  | 
  41  |         await page.getByRole('tab', { name: 'Vector Store' }).click();
  42  |         await expect(page.getByText(STREAMED.vector)).toBeVisible();
  43  | 
  44  |         await page.getByRole('tab', { name: 'Screenshots' }).click();
  45  |         await expect(page.getByRole('img', { name: STREAMED_SCREENSHOT_NAME })).toBeVisible();
  46  |         await expect(page.getByRole('tabpanel', { name: 'Screenshots' }).getByRole('link')).toHaveText([
  47  |             TABS_SCREENSHOT_URL,
  48  |             TABS_SCREENSHOT_NEWER_URL,
  49  |             TABS_SCREENSHOT_NEWEST_URL,
  50  |             STREAMED_SCREENSHOT_URL,
  51  |         ]);
  52  | 
  53  |         await page.getByRole('tab', { name: 'Files' }).click();
  54  |         await expect(page.getByRole('treeitem', { name: new RegExp(TABS_FILE_NAME) })).toContainText(
  55  |             STREAMED_FILE_SIZE_RENDERED,
  56  |         );
  57  | 
  58  |         await page.getByRole('tab', { name: 'Terminal' }).click();
  59  |         await expect(async () => {
  60  |             expect(await readTerminalBuffer(page)).toContain(STREAMED.terminal);
  61  |         }).toPass();
  62  | 
  63  |         expectCleanPage(pageErrorLog);
  64  |     });
  65  | 
  66  |     test.describe('a revised message', () => {
  67  |         test.use({
  68  |             cassette: variedMessagesCassette({
  69  |                 subscriptions: {
  70  |                     messageLogUpdated: [
  71  |                         {
  72  |                             frames: [
  73  |                                 {
  74  |                                     delayMs: 60,
  75  |                                     payload: {
  76  |                                         data: {
  77  |                                             messageLogUpdated: makeMessage('501', '5', { message: REVISED_ANSWER }),
  78  |                                         },
  79  |                                     },
  80  |                                 },
  81  |                             ],
  82  |                             variables: { flowId: '5' },
  83  |                         },
  84  |                     ],
  85  |                 },
  86  |             }),
  87  |         });
  88  | 
  89  |         test('replaces the message in place instead of appending a second one', async ({ page, pageErrorLog }) => {
  90  |             await page.goto('/flows/5?tab=automation');
  91  | 
  92  |             await expect(page.getByText(REVISED_ANSWER)).toBeVisible();
  93  |             await expect(page.getByText(VARIED_MESSAGES[0]!.message)).toBeHidden();
  94  |             await expect(page.locator(MESSAGE_ID_SELECTOR)).toHaveCount(VARIED_MESSAGES.length);
  95  | 
  96  |             expectCleanPage(pageErrorLog);
  97  |         });
  98  |     });
  99  | });
  100 | 
```