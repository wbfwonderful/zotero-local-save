var CodexZoteroBridge = {
  id: "codex-zotero-bridge@example.com",
  endpoints: ["/codex/ping", "/codex/savePaper", "/codex/createCollection"],

  install() {},
  uninstall() {},

  async startup() {
    this.registerEndpoints();
    Zotero.debug("Codex Zotero Bridge started");
  },

  async shutdown() {
    for (const path of this.endpoints) {
      delete Zotero.Server.Endpoints[path];
    }
    Zotero.debug("Codex Zotero Bridge stopped");
  },

  registerEndpoints() {
    const pingEndpoint = Zotero.Server.Endpoints["/codex/ping"] = function() {};
    pingEndpoint.prototype = {
      supportedMethods: ["GET"],
      init(_data, sendResponseCallback) {
        sendResponseCallback(200, "application/json", JSON.stringify({
          ok: true,
          service: "codex-zotero-bridge"
        }));
      }
    };

    const saveEndpoint = Zotero.Server.Endpoints["/codex/savePaper"] = function() {};
    saveEndpoint.prototype = {
      supportedMethods: ["POST"],
      supportedDataTypes: ["application/json"],
      init(postData, sendResponseCallback) {
        Promise.resolve()
          .then(async () => {
            const payload = CodexZoteroBridge.parsePayload(postData);
            const result = await CodexZoteroBridge.savePaper(payload);
            sendResponseCallback(200, "application/json", JSON.stringify({
              ok: true,
              ...result
            }));
          })
          .catch(error => {
            Zotero.logError(error);
            sendResponseCallback(500, "application/json", JSON.stringify({
              ok: false,
              error: String(error && error.message || error)
            }));
          });
      }
    };

    const createCollectionEndpoint = Zotero.Server.Endpoints["/codex/createCollection"] = function() {};
    createCollectionEndpoint.prototype = {
      supportedMethods: ["POST"],
      supportedDataTypes: ["application/json"],
      init(postData, sendResponseCallback) {
        Promise.resolve()
          .then(async () => {
            const payload = CodexZoteroBridge.parsePayload(postData);
            const libraryID = payload.libraryID || Zotero.Libraries.userLibraryID;
            const collection = await CodexZoteroBridge.getOrCreateCollectionPath(libraryID, payload.collectionPath);
            sendResponseCallback(200, "application/json", JSON.stringify({
              ok: true,
              collectionKey: collection ? collection.key : null,
              collectionID: collection ? collection.id : null
            }));
          })
          .catch(error => {
            Zotero.logError(error);
            sendResponseCallback(500, "application/json", JSON.stringify({
              ok: false,
              error: String(error && error.message || error)
            }));
          });
      }
    };
  },

  parsePayload(data) {
    if (!data) {
      return {};
    }
    if (typeof data === "string") {
      return JSON.parse(data);
    }
    return data;
  },

  async savePaper(payload) {
    const itemData = payload.item || {};
    const pdfPath = payload.pdfPath;
    if (!pdfPath || !pdfPath.toLowerCase().endsWith(".pdf")) {
      throw new Error("pdfPath must point to a PDF file");
    }

    const item = new Zotero.Item(itemData.itemType || "journalArticle");
    for (const [field, value] of Object.entries(itemData)) {
      if (field === "itemType" || field === "creators" || value == null || value === "") {
        continue;
      }
      item.setField(field, value);
    }
    if (Array.isArray(itemData.creators)) {
      item.setCreators(itemData.creators);
    }
    if (Array.isArray(payload.tags)) {
      item.setTags(payload.tags.map(tag => typeof tag === "string" ? { tag } : tag));
    }

    const itemID = await item.saveTx();
    const collection = await this.resolveCollection(item.libraryID, payload);
    if (collection) {
      await Zotero.DB.executeTransaction(async () => {
        await collection.addItem(itemID);
      });
    }

    const attachment = await Zotero.Attachments.importFromFile({
      file: pdfPath,
      parentItemID: itemID,
      libraryID: item.libraryID,
      title: itemData.title ? itemData.title + ".pdf" : "Full Text PDF"
    });

    return {
      itemKey: item.key,
      attachmentKey: attachment.key,
      collectionKey: collection ? collection.key : null
    };
  },

  async resolveCollection(libraryID, payload) {
    if (payload.collectionKey) {
      const collection = Zotero.Collections.getByLibraryAndKey(libraryID, payload.collectionKey);
      if (!collection) {
        throw new Error("Collection key not found: " + payload.collectionKey);
      }
      return collection;
    }
    if (!payload.collectionPath) {
      return null;
    }
    return this.getOrCreateCollectionPath(libraryID, payload.collectionPath);
  },

  async getOrCreateCollectionPath(libraryID, rawPath) {
    const parts = String(rawPath)
      .split("/")
      .map(part => part.trim())
      .filter(Boolean);
    if (!parts.length) {
      return null;
    }

    let parentID = null;
    let current = null;
    for (const name of parts) {
      const children = parentID
        ? Zotero.Collections.getByParent(parentID, false, false)
        : Zotero.Collections.getByLibrary(libraryID, false, false);
      current = children.find(c => c.name === name);
      if (!current) {
        current = new Zotero.Collection({
          libraryID,
          name,
          parentID
        });
        await current.saveTx();
      }
      parentID = current.id;
    }
    return current;
  }
};

function install(data, reason) {
  return CodexZoteroBridge.install(data, reason);
}

function uninstall(data, reason) {
  return CodexZoteroBridge.uninstall(data, reason);
}

function startup(data, reason) {
  return CodexZoteroBridge.startup(data, reason);
}

function shutdown(data, reason) {
  return CodexZoteroBridge.shutdown(data, reason);
}
