const fileInput = document.querySelector("#file-input");
const uploadStatus = document.querySelector("#upload-status");
const documentList = document.querySelector("#document-list");
const messages = document.querySelector("#messages");
const askForm = document.querySelector("#ask-form");
const questionInput = document.querySelector("#question");
const askButton = askForm.querySelector("button");

let documents = [];

async function request(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : "Something went wrong.";
    throw new Error(detail);
  }
  return response.status === 204 ? null : response.json();
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function loadDocuments() {
  documents = await request("/api/documents");
  renderDocuments();
}

function renderDocuments() {
  documentList.replaceChildren();
  if (documents.length === 0) {
    documentList.append(element("li", "empty", "No documents yet."));
    return;
  }

  for (const doc of documents) {
    const pages = doc.has_page_numbers
      ? `${doc.page_count} page${doc.page_count === 1 ? "" : "s"}`
      : "Page numbers not available";
    const info = element("div");
    info.append(element("strong", "", doc.filename), element("small", "", pages));

    const deleteButton = element("button", "delete", "Delete");
    deleteButton.addEventListener("click", () => deleteDocument(doc));

    const item = element("li", "document");
    item.append(info, deleteButton);
    documentList.append(item);
  }
}

async function uploadFiles(files) {
  fileInput.disabled = true;
  uploadStatus.replaceChildren();

  for (const file of files) {
    const line = element("li", "", `Processing ${file.name}...`);
    uploadStatus.append(line);
    const form = new FormData();
    form.append("files", file);
    try {
      await request("/api/documents", { method: "POST", body: form });
      line.textContent = `${file.name} is ready.`;
      line.className = "success";
    } catch (error) {
      line.textContent = error.message;
      line.className = "error";
    }
  }

  fileInput.disabled = false;
  fileInput.value = "";
  await loadDocuments();
}

async function deleteDocument(doc) {
  if (!confirm(`Delete ${doc.filename}?`)) return;
  try {
    await request(`/api/documents/${doc.doc_id}`, { method: "DELETE" });
  } catch (error) {
    alert(error.message);
  }
  await loadDocuments();
}

function addMessage(className, text) {
  messages.querySelector(".hint")?.remove();
  const message = element("div", `message ${className}`, text);
  messages.append(message);
  message.scrollIntoView({ behavior: "smooth", block: "end" });
  return message;
}

function citationCard(citation) {
  const doc = documents.find((item) => item.doc_id === citation.doc_id);
  const hasPage = doc && doc.has_page_numbers;
  const card = element(hasPage ? "a" : "div", "citation");
  if (hasPage) {
    card.href = `/api/documents/${citation.doc_id}/file#page=${citation.page}`;
    card.target = "_blank";
    card.rel = "noopener";
  }

  const source = hasPage
    ? `${citation.filename}, page ${citation.page}`
    : `${citation.filename}, page numbers not available`;
  card.append(element("span", "source", source), element("q", "", citation.quote));
  return card;
}

askForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question) return;

  addMessage("question", question);
  questionInput.value = "";
  askButton.disabled = true;
  const answer = addMessage("answer pending", "Searching the documents...");

  try {
    const result = await request("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    answer.className = "message answer";
    answer.replaceChildren(element("p", "", result.answer));
    for (const citation of result.citations) {
      answer.append(citationCard(citation));
    }
  } catch (error) {
    answer.className = "message error";
    answer.textContent = error.message;
  } finally {
    askButton.disabled = false;
    questionInput.focus();
    answer.scrollIntoView({ behavior: "smooth", block: "end" });
  }
});

fileInput.addEventListener("change", () => uploadFiles([...fileInput.files]));

loadDocuments().catch((error) => {
  documentList.replaceChildren(element("li", "error", error.message));
});
