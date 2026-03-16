# Story 7.6: Dynamic Web Interaction - Page Navigation & Filters

**As a user,**  
I want the agent to interact with website elements (click buttons, fill forms, select dates),  
So that I can extract data that is only available after making specific selections or navigating complex filters.

## User Narrative
In the "Manali Homestay" use case, basic extraction failed to show availability because the dates were hidden behind a filter. With this story, Manus will be able to:
1. Navigate to a URL.
2. Apply filters (e.g., set check-in/check-out dates).
3. Click "Search" or "Apply".
4. Extract the updated results.

## Acceptance Criteria
- **Tool Logic**: A new `interact_with_web` tool is available.
- **Action Support**: Supports `click(selector)`, `type(selector, text)`, and `select(selector, value)`.
- **Stateful Extraction**: The tool returns the markdown content of the page *after* all actions are completed.
- **Error Handling**: Gracefully handles missing selectors or timeouts.

## Tech Tasks
- [ ] Implement `PlaywrightActionProvider` in `tools/extraction_provider.py`.
- [ ] Create `interact_with_web` tool definition in `RLMTools`.
- [ ] Implement a headless browser session that executes a sequence of Playwright commands.
- [ ] Verify with a test case (e.g., searching on a demo site or simulated filter).
