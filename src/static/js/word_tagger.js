const suggestionsContainer = document.getElementById("suggestions");
let suggestionRequest = 0;

// ---- per-field suggestions ----
const fieldPickers = [
    { key: "lemma",    input: lemmaInput,    list: document.getElementById("lemma-options") },
    { key: "grammar",  input: grammarInput,  list: document.getElementById("grammar-options") },
    { key: "greek",    input: greekInput,    list: document.getElementById("greek-options") },
    { key: "armenian", input: armenianInput, list: document.getElementById("armenian-options") },
    { key: "english",  input: englishInput,  list: document.getElementById("english-options") },
];

let fieldOptions = {};  // { lemma: [...], grammar: [...], ... }

function hideFieldLists() {
    fieldPickers.forEach(({ list }) => list.classList.add("d-none"));
}

// Unique, non-empty values per field, in the order the server ranked them
function collectFieldOptions(suggestions) {
    fieldOptions = {};
    for (const { key } of fieldPickers) {
        fieldOptions[key] = [...new Set(suggestions.map(s => s[key]).filter(Boolean))];
    }
}

function renderFieldOptions({ key, input, list }, filter = "") {
    const needle = filter.trim().toLowerCase();
    const options = (fieldOptions[key] || []).filter(value => value.toLowerCase().includes(needle));

    list.replaceChildren(...options.map(value => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "list-group-item list-group-item-action py-1 form-control-custom rounded-0 text-break";
        button.textContent = value;
        button.addEventListener("click", () => {
            input.value = value;
            list.classList.add("d-none");
        });
        return button;
    }));

    list.classList.toggle("d-none", options.length === 0);
}

for (const picker of fieldPickers) {
    // show every option on focus, filter while typing
    picker.input.addEventListener("focus", () => {
        hideFieldLists();
        renderFieldOptions(picker);
    });
    picker.input.addEventListener("input", () => renderFieldOptions(picker, picker.input.value));
}

// click anywhere outside a field -> close its dropdown
document.addEventListener("mousedown", event => {
    if (!event.target.closest(".field-picker")) hideFieldLists();
});

function clearSuggestions() {
    suggestionRequest++;  // makes any pending response outdated
    suggestionsContainer.replaceChildren();
    fieldOptions = {};
    hideFieldLists();
}


function appendText(parent, className, text) {
    const element = document.createElement("span");
    element.className = className;
    element.textContent = text;
    parent.appendChild(element);
}

function createSuggestionCard(suggestion) {
    const card = document.createElement("div");
    card.type = "div";
    card.className = "form-control-custom text-start text-break w-100 p-2";

    appendText(card, "d-block small fw-bold", suggestion.lemma || "—");
    appendText(card, "d-block small", `მორფ.: ${suggestion.grammar || "—"}`);
    appendText(card, "d-block small", `ბერძ.: ${suggestion.greek || "—"}`);
    appendText(card, "d-block small", `სომხ.: ${suggestion.armenian || "—"}`);
    appendText(card, "d-block small", `ინგლ.: ${suggestion.english || "—"}`);
    appendText(card, "d-block small text-end mt-1", `გამოყენებულია ${suggestion.count}-ჯერ`);

    return card;
}

document.getElementById("autoFill").addEventListener("click", async () => {
    clearSuggestions();
    const requestNumber = suggestionRequest;

    try {
        const response = await fetch(`/word/${currentlySelectedId}`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const suggestions = await response.json();
        if (requestNumber !== suggestionRequest) return;

        collectFieldOptions(suggestions);   

        if (suggestions.length === 0) {
            appendText(suggestionsContainer, "small", "შემოთავაზებები ვერ მოიძებნა");
        } else {
            suggestionsContainer.append(...suggestions.map(createSuggestionCard));
        }
    } catch (error) {
        if (requestNumber !== suggestionRequest) return;
        appendText(suggestionsContainer, "small text-danger", "შემოთავაზებების ჩატვირთვა ვერ მოხერხდა");
    }
});

// Capture phase: runs when a word is selected or the close button is clicked
document.addEventListener("click", event => {
    if (event.target.closest(".paragraph-word, #closeDetailsBtn")) clearSuggestions();
}, true);

// Other ways Bootstrap closes the drawer, such as Esc
document.getElementById("wordDetailsDrawer").addEventListener("hide.bs.offcanvas", clearSuggestions);

// suggestions
