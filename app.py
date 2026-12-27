import math
import chromadb
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

@st.cache_resource
def load():
    df = pd.read_csv("data/places.csv")
    docs = (df["name"] + ". " + df["category"] + " in " + df["area"] + ". " + df["description"]).tolist()
    col = chromadb.Client().get_or_create_collection("places")
    col.upsert(ids=[str(i) for i in df.index], documents=docs,
               metadatas=df[["area", "category"]].to_dict("records"))
    return df, col

def km_between(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, [*a, *b])
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

df, col = load()
st.title("Kathmandu Tourist Guide")
pick = st.selectbox("Try a question", ["temple in Patan", "stupa with a view", "where is the zoo"])
own = st.text_input("Or ask your own")
here = st.selectbox("Which area are you in?", df["area"].unique())

if st.button("Search"):
    question = own or pick
    filters = [{c: v} for c in ["area", "category"] for v in df[c].unique() if v.lower() in question.lower()]
    where = {"$and": filters} if len(filters) > 1 else (filters[0] if filters else None)
    result = col.query(query_texts=[question], n_results=3, where=where)
    ids = result["ids"][0]

    if not ids or result["distances"][0][0] > 1.3:
        st.warning("Sorry, Neha has not included this information in this guide yet. "
                   "I can help with temples, stupas, heritage places and the zoo.")
    else:
        row = df[df["area"] == here].iloc[0]
        start = [row["latitude"], row["longitude"]]
        my_map = folium.Map(location=start)
        folium.Marker(start, tooltip="You are here", icon=folium.Icon(color="red")).add_to(my_map)
        points = [start]
        for i in ids:
            place = df.loc[int(i)]
            point = [place["latitude"], place["longitude"]]
            label = f"{place['name']}: {km_between(start, point):.1f} km"
            st.write(f"**{label}**. {place['description']}")
            folium.Marker(point, tooltip=folium.Tooltip(label, permanent=True)).add_to(my_map)
            folium.PolyLine([start, point]).add_to(my_map)
            points.append(point)
        my_map.fit_bounds(points)
        st_folium(my_map, width=700, returned_objects=[])