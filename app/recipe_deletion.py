"""Remove working recipes without changing saved consumption or snapshots."""
import json
from uuid import UUID

from fastapi import Depends, HTTPException


def install(app, db, auth):
    @app.delete('/recipes/{id}', dependencies=[Depends(auth)])
    async def delete_recipe(id: UUID):
        recipe_id = str(id)
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM recipes WHERE id=?', (recipe_id,)).fetchone():
                raise HTTPException(404, 'Recipe not found')
            # Only working ingredients belong to the deleted definition. Diary
            # portions and other recipes refer through source/snapshots instead.
            ingredients = c.execute("DELETE FROM entries WHERE json_extract(payload,'$.recipe_id')=?",
                                    (recipe_id,)).rowcount
            row = c.execute('SELECT payload FROM preferences WHERE id=1').fetchone()
            removed = []
            if row:
                prefs = json.loads(row['payload'])
                removed = [b['id'] for b in prefs['buttons']
                           if b['entry'].get('type') == 'recipe' and b['entry'].get('recipe_id') == recipe_id]
                if removed:
                    prefs['buttons'] = [b for b in prefs['buttons'] if b['id'] not in removed]
                    prefs['version'] += 1
                    c.execute('UPDATE preferences SET payload=? WHERE id=1', (json.dumps(prefs),))
                    c.executemany('DELETE FROM button_images WHERE id=?', [(key,) for key in removed])
            c.execute('DELETE FROM recipes WHERE id=?', (recipe_id,))
        # Version archives, originals, nested snapshots and saved plans remain
        # available. No Health correction is required: no intake was changed.
        return {'deleted': 1, 'deleted_ingredients': ingredients, 'removed_buttons': len(removed)}
