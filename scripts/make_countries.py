"""Writes data/artist_countries.csv (manually curated; edit the CSV to correct entries)."""
import csv
from pathlib import Path

GROUPS = {
"United Kingdom": "The Adventures Of Stevie V|Anne-Marie|ArrDee|Arctic Monkeys|Artemas|Atomic Kitten|BL3SS|Baddiel, Skinner|Badger|Bakar|Band Aid|Becky Hill|Billy Gillies|Bou|Bring Me The Horizon|CamrinWatsin|Calvin Harris|Catfish and the Bottlemen|Central Cee|Charli xcx|Charlotte Plank|Chase & Status|Chris Rea|Clavish|Clementine Douglas|Coldplay|D-Block Europe|D.O.D|Dave|Declan McKenna|Dua Lipa|Ed Sheeran|Eliza Rose|Ella Henderson|Ellie Goulding|Elton John|Fat Les|Fleetwood Mac|Flex (UK)|Florence + The Machine|Flowdan|Fred again..|Fredo|George Ezra|Glass Animals|Good Neighbours|GRM Daily|Hannah Boleyn|Hannah Laing|Harry Styles|Headie One|Hedex|Interplanetary Criminal|J Hus|JADE|Joel Corry|John Lennon|Jona Lewie|Jordan Adetunji|Jorja Smith|Jungle|K-Trap|KSI|Kenya Grace|LF SYSTEM|Leona Lewis|Lewis Capaldi|Liam Payne|The Lightning Seeds|Mae Muller|Mae Stephens|Mud|Myles Smith|Natasha Bedingfield|Nathan Dawe|Ndotz|New Order|Nines|Oasis|One Direction|Paris Paloma|Paul McCartney|Perrie|PinkPantheress|Pozer|Pretenders|RAYE|Rudimental|Sam Fender|Sam Smith|Shakin' Stevens|Skepta|Slade|Sophie Ellis-Bextor|Stormzy|Switch Disco|Tears For Fears|The Beatles|The Kooks|The Last Dinner Party|The Pogues|The Verve|Tom Grennan|Tom Odell|Toploader|Two Door Cinema Club|Van Morrison|Vibe Chemistry|Wham!|Wizzard|goddard.|venbee",
"United States": "*NSYNC|21 Savage|4batz|Addison Rae|Alex Warren|Anderson .Paak|Andrew Gold|Andy Williams|Ava Max|BabyTron|Bebe Rexha|Benson Boone|Beyoncé|Big Sean|Bill Withers|Billie Eilish|Bing Crosby|Black Eyed Peas|Blake Shelton|Bobby \"Boris\" Pickett & The Crypt-Kickers|Bobby Helms|Brenda Lee|Brett Eldredge|Britney Spears|Bruce Springsteen|Bruno Mars|Bryson Tiller|Burl Ives|Busta Rhymes|CHIKA|Chappell Roan|Cher|Chris Brown|Chuck Berry|Coi Leray|Cynthia Erivo|Darlene Love|Dasha|David Kushner|Dean Martin|Djo|Doja Cat|Dominic Fike|Donny Hathaway|Eagles|Earth, Wind & Fire|Eartha Kitt|Elvis Presley|Eminem|Flatland Cavalry|Flo Milli|Flo Rida|Frank Ocean|Frank Sinatra|Fred Astaire|Future|Gigi Perez|Gracie Abrams|Gunna|Ice Spice|It's Nique|J. Cole|JID|JVKE|Jack Harlow|Journey|Kali|Kanye West|Kelly Clarkson|Kendrick Lamar|Kings of Leon|Lady Gaga|Lana Del Rey|Latto|Laufey|Lay Bankz|Libianca|Lil Baby|Lil Durk|Lil Mabu|Lil Uzi Vert|Lily-Rose Depp|Linkin Park|Lizzo|Lizzy McAlpine|Lord Huron|Luke Combs|Lyrical Lemonade|MK|Madonna|Mariah Carey|Mark Ambor|Marvin Gaye|Megan Thee Stallion|Metro Boomin|Michael Jackson|Michael Marcagi|Miguel|Miley Cyrus|Mitski|Morgan Wallen|Nat King Cole|Nate Dogg|Neil Diamond|Nicki Minaj|Noah Kahan|Offset|Oliver Anthony Music|Olivia Rodrigo|OneRepublic|Otis Redding|Outkast|Perry Como|Playboi Carti|Post Malone|Princess Superstar|Quavo|Rachel Zegler|Ray Parker Jr.|Richy Mitch & The Coal Miners|Rick James|Rockwell|Ryan Gosling|SZA|Sabrina Carpenter|Selena Gomez|Shaboozey|Stephen Sanchez|Stevie Wonder|Tammi Terrell|Taylor Swift|Teddy Swims|The Beach Boys|The Blessed Madonna|The Goo Goo Dolls|The Jackson 5|The Killers|The Lumineers|The Neighbourhood|The Ronettes|Tina Turner|Tommy Richman|Tracy Chapman|Travis Scott|Trippie Redd|Ty Dolla $ign|Tyler, The Creator|WALK THE MOON|Whitney Houston|Wicked Movie Cast|YG Marley|Young Thug|Zach Bryan|blink-182|¥$|Ariana Grande|Jonas Brothers",
"Ireland": "Hozier|Niall Horan|Sinéad O'Connor|Fontaines D.C.|The Cranberries|Jazzy",
"Canada": "Drake|The Weeknd|Justin Bieber|Michael Bublé|Shania Twain|Tate McRae",
"Australia": "Sonny Fodera|Sia|Ocean Alley|Vance Joy|The Kid LAROI|Crowded House|Kylie Minogue|Troye Sivan",
"New Zealand": "Lorde", "Sweden": "Loreen|ABBA|Zara Larsson", "Norway": "Alessandra|a-ha|Kygo",
"Finland": "Käärijä", "Denmark": "Aqua", "Germany": "Adam Port|Keinemusik",
"Netherlands": "ANOTR|Abel Balder|Joost|Mason", "Belgium": "Lost Frequencies|Stromae",
"France": "David Guetta|Pomme|Tiakola", "Italy": "Gala|Robert Miles", "Switzerland": "Nemo",
"Croatia": "Baby Lasagna", "Israel": "Noa Kirel", "South Korea": "BTS|Jung Kook|Jimin|JENNIE|FIFTY FIFTY|Peggy Gou|ROSÉ",
"Japan": "XG", "India": "Hanumankind|Kalmi", "South Africa": "Tyla", "Nigeria": "Rema|Burna Boy|Tems|Obongjayar",
"Saint Kitts and Nevis": "Byron Messia", "Brazil": "Anitta", "Puerto Rico": "Bad Bunny|José Feliciano", "Barbados": "Rihanna",
}
# Mark Ronson was born in London and is British-American; treated as United Kingdom.
GROUPS["United Kingdom"] += "|Mark Ronson"

out = Path(__file__).resolve().parents[1] / "data" / "artist_countries.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["artist", "country"])
    for country, names in GROUPS.items():
        for n in names.split("|"):
            if not n.endswith("-skip"):
                w.writerow([n, country])
