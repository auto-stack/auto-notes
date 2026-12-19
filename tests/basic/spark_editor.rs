//! Test-only driver for an unmodified, generated Notes translation unit.
//! No window, alternate store, database code or service implementation.
mod product {
    include!(env!("NOTES_GENERATED_RS"));

    pub fn exercise() {
        use std::io::{self, BufRead, Write};

        install_generated_ui_host();
        let mut editor = EditorPanel::new();
        let mut lines = io::stdin().lock().lines();
        loop {
            let s = &editor.store;
            let observation = serde_json::json!({
                "id": s.draft_id, "body": s.draft_body, "revision": s.draft_revision,
                "dirty": s.dirty, "conflict": s.conflict, "title": s.draft_title,
                "count": s.notes.len(), "search": s.search,
            });
            println!("NOTES_OBS {observation}");
            io::stdout().flush().unwrap();
            let Some(line) = lines.next() else { break };
            let (name, value): (String, Option<String>) =
                serde_json::from_str(&line.unwrap()).unwrap();
            match name.as_str() {
                "NewNote" => editor.store.on(NotesStoreMsg::NewNote),
                "SetSearch" => editor.store.on(NotesStoreMsg::SetSearch(value.unwrap())),
                _ => assert!(editor.dispatch_named(&name, value.as_deref())),
            }
        }
    }
}

// The emitter references the companion modules at the crate root.
pub use product::*;

fn main() {
    product::exercise();
}
