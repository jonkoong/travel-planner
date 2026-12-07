# Tacoma Drinks - Reddit Sentiment Synthesis

## 1. Aggregate leaderboard

| #   | Entity               | Drink to order              | Remarks                                                                      |
| --- | -------------------- | --------------------------- | ---------------------------------------------------------------------------- |
| 1   | Mad Hat Tea Co       | matcha                      | near the Dome, and the only place recommended for tea twice over             |
| 2   | Bar Rosa             | Texas Sun cocktail          | the cocktail answer and the pizza answer are the same door                   |
| 3   | Berliner             | German beer                 | Pacific Ave; the only bar where the beer list is the argument                |
| 4   | Parkway Tavern       | beer                        | the answer to what to order is any of them                                   |
| 5   | Naomi Joe Coffee     | matcha, coffee              | the matcha recommendation and the coffee recommendation are the same counter |
| 6   | Sana'a Cafe          | pistachio matcha latte      | plain matcha is called too mellow for people who whisk at home               |
| 7   | Common Ground Coffee | matcha                      | good on two separate visits                                                  |
| 8   | Outer Dark           | coffee                      | named in the same clause as Campfire                                         |
| 9   | Sol Boba             | strawberry matcha           | South Tacoma Way                                                             |
| 10  | Boom Boom Room       | house infused gin and tonic | the one cocktail named for the drink itself                                  |

## 2. The types

| Type | Examples |
| --- | --- |
| Tea houses & matcha-first cafés | matcha · any other tea |
| Matcha at a coffee or café counter | matcha latte · pistachio matcha latte · plain matcha |
| Flavoured matcha & bubble tea | strawberry matcha · prepared matcha · bubble tea |
| Buying matcha to take home | matcha powder |
| Cocktails & wine | Texas Sun cocktail · house infused gin and tonic · tropical drinks · spicy cocktails |
| Beer & taprooms | German beer · beer off the menu |
| Coffee | coffee · Marbled cold brew |

## 3. Per-type rankings

### Tea houses & matcha-first cafés
| # | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| 1 | Mad Hat Tea Co | [map (Broadway)](https://www.google.com/maps/search/?api=1&query=Mad+Hat+Tea+Company+924+Broadway+Tacoma+WA+98402) | matcha, any other tea | *"Mad Hat Tea Co near the Dome is a gem if you're looking for good matcha"*; the whole answer elsewhere is a bare *"Mad Hat Tea"* |
| 2 | Jin Jin Matcha | [map (Pacific Ave)](https://www.google.com/maps/search/?api=1&query=Jin+Jin+Matcha+1019+Pacific+Ave+Tacoma+WA+98402) | matcha | *"Jin Jin matcha which is the only place I've been to where I enjoyed it"* |
| 3 | curran | [map (N 30th St)](https://www.google.com/maps/search/?api=1&query=Curran+Coffee+2123+N+30th+St+Tacoma+WA+98403) | matcha | *"curran is my favorite spot"* |

### Matcha at a coffee or café counter
| # | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| 1 | Sana'a Cafe | [map (S 38th St)](https://www.google.com/maps/search/?api=1&query=Sanaa+Cafe+2505+S+38th+St+Suite+A100A+Tacoma+WA+98409) | pistachio matcha latte | *"a pistachio matcha latte from Sana'a Cafe on 38th in Tacoma and it's a new go-to"*; answered by *"their plain matcha once and it was suuuper mellow, not as grassy as I like it"* |
| 2 | Common Ground Coffee | [map (Tacoma Ave S)](https://www.google.com/maps/search/?api=1&query=Common+Ground+Coffee+2313+Tacoma+Ave+S+Tacoma+WA+98402) | matcha | *"I had a nice one at Common Ground Coffee but I haven't shopped around to compare"*; *"Common Ground has been good both times I've been!"* |
| 3 | Naomi Joe Coffee | [map (Jefferson Ave)](https://www.google.com/maps/search/?api=1&query=Naomi+Joe+Coffee+2101+Jefferson+Ave+Tacoma+WA+98402) | matcha, coffee | *"Naomi Joe (2101 Jefferson Ave, inside 7 Seas Tacoma) has delicious matcha"*; *"Naomi Joe's coffee is inside too"* |
| 4 | Mocambo | - | matcha | *"a barista each at Mocambo and Lux that make excellent matcha, but both locations have other baristas who've clearly never been taught"* |
| 5 | Lux | [map (McKinley Ave)](https://www.google.com/maps/search/?api=1&query=Lux+Perpetua+Coffee+3535+McKinley+Ave+Tacoma+WA) | matcha | the same *"excellent matcha"* verdict covers both shops, and the same comment warns *"other baristas who've clearly never been taught"* |

### Flavoured matcha & bubble tea
| # | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| 1 | Sol Boba | [map (Lakewood)](https://www.google.com/maps/search/?api=1&query=Sol+Boba+8718+S+Tacoma+Way+Suite+B+Lakewood+WA+98499) | strawberry matcha | *"Sol Boba on STW: strawberry matcha"* — the one matcha order pulled out of the food threads |
| 2 | Pho Tai | [map (Lakewood)](https://www.google.com/maps/search/?api=1&query=Pho+Tai+9205+S+Tacoma+Way+Suite+112+Lakewood+WA+98499) | prepared matcha, bubble tea | *"Pho Tai restaurant on South Tacoma Way has good prepared Matcha pre-packaged drinks"*; *"Lots of Bubble Teas and exotic drinks like that too"* |

### Buying matcha to take home
| # | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| 1 | Marlene's | [map (S 38th St)](https://www.google.com/maps/search/?api=1&query=Marlenes+Market+and+Deli+2951+S+38th+St+Tacoma+WA+98409) | matcha powder | *"If you're looking for powder, try Marlene's on 38th"*; *"Powder probably marlenes or central co op"* |
| 2 | Central Co-op | [map (N Pearl St)](https://www.google.com/maps/search/?api=1&query=Central+Co-op+4502+N+Pearl+St+Tacoma+WA+98407) | matcha powder | *"Powder probably marlenes or central co op"* |

### Cocktails & wine
| # | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| 1 | Bar Rosa | [map (Hilltop)](https://www.google.com/maps/search/?api=1&query=Bar+Rosa+1202+S+11th+St+Tacoma+WA+98405) | Texas Sun cocktail | *"Texas Sun cocktail, whatever the specialty pizza is, and a cannoli to go"*; *"great cocktails and nicely chosen wine selection"* |
| 2 | Wooden City | [map (Broadway)](https://www.google.com/maps/search/?api=1&query=Wooden+City+1102+Broadway+Ste+102+Tacoma+WA+98402) · [map (Pacific Ave)](https://www.google.com/maps/search/?api=1&query=Wooden+City+714+Pacific+Ave+Tacoma+WA+98402) | - | *"Great drinks, great appetizers, great service, amazing entrees"*; *"nice cocktails and solid happy hour"* |
| 3 | Boom Boom Room | [map (6th Ave)](https://www.google.com/maps/search/?api=1&query=Boom+Boom+Room+3016+6th+Ave+Tacoma+WA+98406) | house infused gin and tonic | *"Boom boom room - love their house infused gin and tonic"* |
| 4 | Devil's Reef | [map (Court C)](https://www.google.com/maps/search/?api=1&query=Devils+Reef+706+Court+C+Tacoma+WA+98402) | tropical drinks | *"Devil's Reef for drinks"*; *"tropical drinks at Devil's Reef"* |
| 5 | Church Cantina | [map (South Tacoma Way)](https://www.google.com/maps/search/?api=1&query=The+Church+Cantina+5240+South+Tacoma+Way+Tacoma+WA+98409) | spicy cocktails | *"Their drinks are really good too and they make their own habanero tincture if you like spicy cocktails"* |

### Beer & taprooms
| # | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| 1 | Berliner | [map (Pacific Ave)](https://www.google.com/maps/search/?api=1&query=Berliner+Beerhall+2401+Pacific+Ave+Tacoma+WA+98402) | German beer | *"All fresh food, amazing bartenders, and all German beer"*; *"Not the usual tap of space dust and Mac n jacks that you find in most other bars around here"* |
| 2 | Parkway Tavern | [map (N I St)](https://www.google.com/maps/search/?api=1&query=Parkway+Tavern+313+N+I+St+Tacoma+WA+98403) | beer off the menu | *"Go and get any beer off the menu they're all good"*; *"Parkway for burgers and beer"* |
| 3 | E9 | [map (Fawcett Ave)](https://www.google.com/maps/search/?api=1&query=E9+Brewing+2506+Fawcett+Ave+Tacoma+WA+98402) · [map (N Pine St)](https://www.google.com/maps/search/?api=1&query=E9+Firehouse+%26+Gastropub+611+N+Pine+St+Tacoma+WA) | - | *"Peaks and Pints and E9 brewery are other faves"* |
| 4 | Peaks and Pints | [map (N 26th St)](https://www.google.com/maps/search/?api=1&query=Peaks+and+Pints+3816+N+26th+St+Ste+B+Tacoma+WA+98407) | - | *"Peaks and Pints for taproom"*; the brewery named in the same breath as *"E9 brewery"* |
| 5 | The Red Hot | [map (6th Ave)](https://www.google.com/maps/search/?api=1&query=The+Red+Hot+2914+6th+Ave+Tacoma+WA+98406) | beer | *"Red Hot for hot dogs and beer"* |

### Coffee
| # | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| 1 | Corina's | [map (Fawcett Ave)](https://www.google.com/maps/search/?api=1&query=Corina+Bakery+602+Fawcett+Ave+Tacoma+WA+98402) | coffee | *"Corinas has my favorite baked goods and good coffee"*; answered by *"Corina's sucks for both coffee and food"* |
| 2 | Outer Dark | [map (Market St)](https://www.google.com/maps/search/?api=1&query=Outer+Dark+Coffee+750+Market+St+Tacoma+WA+98402) | coffee | *"campfire or outer dark for coffee"* |
| 3 | Naomi Joe Coffee | [map (Jefferson Ave)](https://www.google.com/maps/search/?api=1&query=Naomi+Joe+Coffee+2101+Jefferson+Ave+Tacoma+WA+98402) | coffee | *"Also Naomi Joe's coffee is inside too"*; the same shop is ranked for matcha |
| 4 | Saana | [map (S 38th St)](https://www.google.com/maps/search/?api=1&query=Sanaa+Cafe+2505+S+38th+St+Suite+A100A+Tacoma+WA+98409) | coffee | *"Saana on 38th for pastries and coffee"* |
| 5 | Anthem | [map (Pacific Ave)](https://www.google.com/maps/search/?api=1&query=Anthem+Coffee+%26+Tea+1911+Pacific+Ave+Tacoma+WA+98402) · [map (Point Ruston)](https://www.google.com/maps/search/?api=1&query=Anthem+Coffee+%26+Tea+5005+Main+St+Suite+105+Tacoma+WA+98407) | Marbled cold brew | *"Marbled cold brew & pear/bacon/feta flatbread"* |

### Thin & single-entry categories
| Category | Place | Map | Drink to order | Why |
| --- | --- | --- | --- | --- |
| Matcha, café | Dancing Goats | [map (Point Ruston)](https://www.google.com/maps/search/?api=1&query=Dancing+Goats+Coffee+5101+Yacht+Club+Rd+Tacoma+WA) | matcha | *"I think dancing goats makes a good matcha"* |
| Matcha, café | Gather | [map (6th Ave)](https://www.google.com/maps/search/?api=1&query=Gather+Juice+Co+2612+6th+Ave+Tacoma+WA) | matcha | *"Matcha drink, gather"*; *"Also gather on 6th"* |
| Matcha, drive-up | Ford dealership stand | - | matcha | *"I had a good matcha at the ford dealership on River Road"*; *"They have a cute coffee stand in there"* |
| Cocktails & wine, other | Corbeau | [map (Proctor)](https://www.google.com/maps/search/?api=1&query=Corbeau+3819+N+26th+St+Tacoma+WA+98407) | - | *"great seasonal food and cocktails, wine list is also impressive"* |
| Cocktails & wine, other | Woven | [map (Ruston Way)](https://www.google.com/maps/search/?api=1&query=Woven+Seafood+%26+Chophouse+3017+Ruston+Way+Tacoma+WA+98402) | wine | *"Woven for waterfront and wine to support the tribe but spendy"*; *"(decent happy hour)"* |
| Beer, dive | The 1111 | [map (S 11th St)](https://www.google.com/maps/search/?api=1&query=Peterson+Bros+1111+1111+S+11th+St+Tacoma+WA+98405) | beer | *"1111 for dive bar with tasty sandwiches"*; *"some of the friendliest bartenders in town"* |
| Soju | Chung Ki Wa | [map (Lakewood)](https://www.google.com/maps/search/?api=1&query=Chung+Ki+Wa+8601+S+Tacoma+Way+Lakewood+WA+98499) | soju | *"Pair it with a nice Soju? My goooooodness"* |
| Coffee, roaster | Campfire | [map (Market St)](https://www.google.com/maps/search/?api=1&query=Campfire+Coffee+1554+Market+St+101+Tacoma+WA+98402) | coffee | *"campfire or outer dark for coffee"* |
| Milkshake | Lefty's | [map (University Place)](https://www.google.com/maps/search/?api=1&query=Leftys+Burger+Shack+8317+27th+St+W+University+Place+WA+98466) | milkshakes | *"Lefty's Burger Shack for burgers and milkshakes"* |
| Drive-in shake | Frisko Freeze | [map (Division Ave)](https://www.google.com/maps/search/?api=1&query=Frisko+Freeze+1201+Division+Ave+Tacoma+WA+98403) | shakes | *"Frisko Freeze for cheap quick burgers and shakes"* |

## 4. Interesting notes worth knowing

- The loudest voice in this corpus is the make-it-yourself camp — the person asking *"I never go out to get matcha, only make at home because of how bad it usually is"*, and even the one who found a good one says *"might just stick to my whisk at home for the strong vibes"*; these tables are a shortlist of exceptions, not a scene.
- Whose shift you land on matters more than which shop: *"I found a barista each at Mocambo and Lux that make excellent matcha, but both locations have other baristas who've clearly never been taught"*, and *"in my experience it really depends on who the barista is"*.
- The only drink argument in either Tacoma corpus is tap versus hand-mixed: *"Restaurants somehow convinced us through marketing that cocktails on tap were sexy"*, answered by *"They actually use solid quality booze and house-made demerara syrup"*.
