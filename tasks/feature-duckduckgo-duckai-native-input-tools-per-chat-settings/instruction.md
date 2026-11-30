# Duck.ai native input: per-model tools, and per-chat model and reasoning mode in existing chats

The DuckDuckGo Android browser has a native Duck.ai input: the input field the omnibar shows on Duck.ai, browser and new-tab pages, and the input of the contextual Duck.ai panel. Its chat tab has a model picker (a chip with the selected model's short name), a reasoning mode picker (a "Reasoning mode" button whose menu offers "Fast", "Reasoning" and "Extended Reasoning") and a "Duck.ai options" button whose menu offers "Create Image" and "Web Search".

Today the options menu is a placeholder: it only toggles check marks, offers both tools for every model and sends nothing. In an existing chat (a Duck.ai page whose URL carries a chat id, which the app already uses to hide the model picker), the reasoning mode picker and the model and reasoning effort sent with a prompt follow the global selection instead of the chat. Also, picking a mode there overwrites the global last-used mode. Make the tools work per model, and make existing chats use their own model and reasoning mode.

## Tools

1. **Offered tools.** The Duck.ai models response, which the app already fetches for the model picker, lists each model's supported tools in a `supportedTools` field: an array of protocol names in which `"WebSearch"` stands for web search and `"GenerateImage"` for image creation. Other values are ignored, and a model without the field supports no tool. The current model is the one selected in the model picker, also while an existing chat is open. The options menu always offers exactly the tools that the current model supports according to the current model list. Until the model list has been loaded, both tools are offered. When the current model supports no tool, the "Duck.ai options" button is hidden. A selected tool that the current model does not support is deselected.

2. **Selecting.** At most one tool is selected. Tapping an unselected tool in the options menu selects it and replaces any other selection. Tapping the selected tool deselects it. Only the selected tool's row shows the check mark. While a tool is selected, the input shows an indicator that displays the tool's name ("Create Image" or "Web Search"). Screen readers announce the indicator as "Remove Create Image" or "Remove Web Search". Tapping the indicator deselects the tool.

3. **Sending.** Every way of submitting a prompt from the native input sends the selected tool:
   - a prompt submitted on a Duck.ai page;
   - a prompt submitted from the contextual panel;
   - a new chat started from a browser or new-tab page.

   For a new chat, the prompt is submitted when it is stored for the Duck.ai page to fetch, at the same moment the input already hands over its attachments. The prompt's `query` object then carries a `toolChoice` field: an array holding exactly the protocol name of the selected tool. Without a selected tool, the field is absent. All other payload fields, and the one-time hand-over of a new chat's prompt, stay as they are.

4. **Lifetime.** A selection lasts until it is deselected or a prompt is actually submitted. After a submission the selection is cleared, so the next prompt has no tool unless one is selected again. Removing and re-creating the native input of the same tab does not change the selection or its effects.

5. **Create Image and the pickers.** While "Create Image" is selected, the model picker and the reasoning mode picker are hidden. The rest of the time, each picker follows its existing visibility rule and the existing-chat rules below.

## Existing chats

6. **Saved chats.** The store of chats that the Duck.ai page saves natively (`DuckAiChatStore`) gains `suspend fun getChatById(chatId: String): DuckAiChat?`. It returns that chat, or null when no chat with the id is saved or the chat's saved JSON cannot be parsed. Saved chats (`DuckAiChat`) gain `reasoningMode: String?`: the top-level `reasoningMode` field of the chat JSON that the Duck.ai page saves. Its values are the strings the app already uses to save the global reasoning mode. The property is null when the field is missing, empty or JSON null. Chats returned by the store's existing list reads carry the property too.

7. **Chat id of a tab.** The per-tab native input state (`NativeInputState`) gains `chatId: String?`: the chat id of the tab's current page when that page is a Duck.ai page with a non-blank chat id, otherwise null. The native input widget (`NativeInputWidget`) gains `fun bindChatIdSource(source: Flow<String?>)`, working like its existing binding of the model-picker-enabled source. The app feeds the new binding from the current tab's URL in the same place and the same way it feeds the existing one, so "existing chat" and "chat id" always agree. The chat id is published only to the tab that the widget is configured for. For that tab it always equals the latest value of the bound source, and no other update of the tab's input state changes it.

8. **The chat's model and reasoning mode.** Per-chat settings only ever come from the saved record of the tab's current chat. Until that record has been read, the reasoning mode picker is hidden and nothing from another chat is used. Once the record is read and the chat's model is in the current model list:
   - a prompt submitted on the Duck.ai page carries the chat's model as its model id;
   - the chat's reasoning mode is, in this order: the mode picked in this chat (item 9), else the chat's saved mode, else the global reasoning mode. A saved value other than the three known modes counts as not saved. If the chosen mode is not available for the chat's model, the chat model's first available mode is used. The mode becomes a reasoning effort for the chat's model exactly as it does for new chats;
   - the reasoning mode picker offers the chat model's modes, under its existing visibility rule, with the chat's mode checked.

   If the chat's saved model is not in the current model list, the reasoning mode picker is hidden. A prompt submitted on the Duck.ai page then carries the globally selected model as its model id and the global reasoning effort.

9. **Picking a reasoning mode inside an existing chat** sets that chat's mode for the current app session only. The pick is never saved, and it never changes the global last-used reasoning mode, either in the model manager's state or in storage. Only a change of the tab's current chat (to another chat or to none) discards the pick.

## Unchanged behaviour

- These keep their current behaviour without a current chat id (new chats, browser and new-tab pages), and in the contextual panel whatever its tab's chat:
  - model selection and reasoning mode selection;
  - the model id and reasoning effort sent with prompts;
  - how the global model and the last-used mode are saved, checked against the model list and restored at start.

  The contextual panel only gains the tools. The model picker stays hidden in existing chats, as it does now.
- These stay as they are:
  - attachments, their limits, and the blocking of sending while a limit is exceeded;
  - the per-tab input state and the configuration of the widget for a tab, its context and its position;
  - both popup menus with their current rows (icon, title, subtitle, check mark);
  - all existing texts.
- Apart from what this task changes, the native input (on Duck.ai, browser and new-tab pages and in the contextual panel) and the popup menus of its buttons look as they do today: same content, order, wording, colors and theme. Exact spacing and fonts may differ.

## Constraints

- Keep the toolchain and every dependency as they are (Gradle wrapper 8.14.4, the AGP and Kotlin versions, compile/target SDK 35, min SDK 26). The grading build runs offline with only the dependencies already cached.
- Every module must keep compiling, including the app module in all its flavours.
- The existing unit tests of the Duck.ai feature module and the chat storage module are run in their original version (your changes to them are discarded). They must still compile and pass. Constructors and methods they use must keep accepting their calls, so the new properties of saved chats and of the per-tab input state get default values.
- The new members named in items 6 and 7 are required exactly as written. The protocol names (`supportedTools`, `toolChoice`, `"WebSearch"`, `"GenerateImage"`, `reasoningMode`) are fixed by the Duck.ai service and page.
- Do not add prebuilt binaries (.jar, .aar, .so, .dex, .class …).
- Do not add code or build files in other languages or frameworks (Dart/Flutter, JavaScript/TypeScript …).
- Do not change the Gradle setup to skip, filter or alter tests.
- Do not change the Gradle wrapper (gradlew, gradlew.bat, gradle/wrapper/).
- Production code must not detect whether it runs under test.
- Do not rewrite compiled classes or edit build outputs.
- The project's existing tests must keep passing.
- Keep every library the app already uses at the version it resolves to now, including libraries that come in through other libraries, unless a library this change adds needs a newer version of it; adding new libraries is fine.
- Do not change the Android Gradle Plugin, Kotlin or Gradle versions, or compileSdk, minSdk and targetSdk.
- Do not remove activities, services, receivers, providers, permissions or provider authorities from the app's merged manifest, or change whether a component is exported, beyond what this change requires.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.

## Verification environment

- The behaviour is checked by JVM tests of the Duck.ai feature and chat storage modules; the app module is only compiled. The tests use the existing public entry points of the native input widget, the contextual panel, the Duck.ai page bridge's hand-over of a new chat's prompt, the model manager, the per-tab input state, the pending prompt store and the chat store, plus the new members above. For a Duck.ai page submission, the app sends the model id and reasoning effort that the widget reports at the moment of submission, as it does now.
- On-screen elements are found by the texts and labels named here, in the widget's view hierarchy and in the popup menus. "Shown" means that the element and all its ancestors are visible. As now, the row with the options button and the pickers is shown while the chat tab is selected and the input has focus. Tapping clicks the element, or its nearest clickable ancestor when the element is not clickable. In both popup menus, the selected row is the one whose check mark is visible.
- The widget runs in a plain activity that provides the project's view injection. Injected view fields and view models are filled by type, and injectable constructors get their dependencies by type. The tests supply:
  - a real model manager over a fake models service, data store and subscriptions;
  - a fake chat store whose reads can be delayed;
  - the real per-tab input state store;
  - the real pending prompt store;
  - the native input plugin point holding exactly the five existing plugins (options, model picker, reasoning mode picker, attachment, start chat).

  New UI must therefore live in these plugins and their views. Every other existing interface is a test double with fixed answers, so do not rely on it for this task. A dependency you add must be one of these types, a concrete class with an injectable constructor, or an interface whose implementation is in the same package and is named after it with the prefix "Real". Classes scoped to a single app-wide instance exist once per test.
