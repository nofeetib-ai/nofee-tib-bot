import asyncio
from .db import create_schema, add_category, add_product
async def run():
    await create_schema()
    cats = [("Vitaminlar","Витамины"),("Badlar","БАДы"),("Tibbiy buyumlar","Медтовары"),("Gigiyena","Гигиена")]
    ids = []
    for uz,ru in cats:
        cid = await add_category(uz,ru); ids.append(cid)
    for i,cid in enumerate(ids, start=1):
        for n in range(1,4):
            await add_product(cid, f"Mahsulot {n}", f"Товар {n}", 10000+n*1000, "Demo tavsif","Демо описание", None, None)
    print("✅ Демоданные загружены.")
if __name__ == "__main__":
    asyncio.run(run())
