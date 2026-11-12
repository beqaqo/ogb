const drawerEl = document.getElementById("wordDetailsDrawer")
const drawer = bootstrap.Offcanvas.getOrCreateInstance(drawerEl)

const selectedWord = document.getElementById("selectedWord")
const lemmaInput = document.getElementById("lemma")
const grammarInput = document.getElementById("grammarTags")
const greekInput = document.getElementById("greekText")
const armenianInput = document.getElementById("armenianText")
const englishInput = document.getElementById("georgianText")
const words = document.getElementsByClassName("paragraph-word")

const fields = [lemmaInput, grammarInput, greekInput, armenianInput, englishInput]
const editActions = document.getElementById("editActions") // null for anonymous users

let currentlySelectedId = null;
let activeTooltip = null;
for (let word of words) {
    word.addEventListener("click", () => {
        const isOpen = drawerEl.classList.contains("show");
        const isSameWord = currentlySelectedId === word.dataset.id;

        if (isOpen && isSameWord) {
            drawer.hide();
            word.classList.remove("selected");
            currentlySelectedId = null;
            return;
        }

        document.querySelector(".selected")?.classList.remove("selected");
        word.classList.add("selected");

        selectedWord.innerText = word.dataset.text;
        lemmaInput.value = word.dataset.lemma;
        grammarInput.value = word.dataset.grammar;
        greekInput.value = word.dataset.greek;
        armenianInput.value = word.dataset.armenian;
        englishInput.value = word.dataset.english;
        currentlySelectedId = word.dataset.id;

        const editable = word.dataset.editable === "1";
        fields.forEach(f => {
            f.disabled = !editable;
            f.readOnly = !editable;
        });
        editActions?.classList.toggle("d-none", !editable);

        drawer.show();
    });

    word.addEventListener("mouseenter", () => {
        if (activeTooltip) {
            activeTooltip.remove();
        }

        const tooltip = document.createElement("div");
        tooltip.className = "word-tooltip";

        const content = [];
        if (word.dataset.lemma) content.push(`<strong>ლემა:</strong> ${word.dataset.lemma}`);
        if (word.dataset.grammar) content.push(`<strong>თეგები:</strong> ${word.dataset.grammar}`);
        if (word.dataset.greek) content.push(`<strong>ბერძ.:</strong> ${word.dataset.greek}`);
        if (word.dataset.armenian) content.push(`<strong>სომხ.:</strong> ${word.dataset.armenian}`);
        if (word.dataset.english) content.push(`<strong>ინგ.:</strong> ${word.dataset.english}`);

        tooltip.innerHTML = content.join("<br>");
        document.body.appendChild(tooltip);

        const rect = word.getBoundingClientRect();
        tooltip.style.position = "fixed";
        tooltip.style.left = (rect.left + rect.width / 2) + "px";
        tooltip.style.top = (rect.top - 10) + "px";
        tooltip.style.transform = "translateX(-50%) translateY(-100%)";

        activeTooltip = tooltip;
    })

    word.addEventListener("mouseleave", () => {
        if (activeTooltip) {
            activeTooltip.remove();
            activeTooltip = null;
        }
    });
}