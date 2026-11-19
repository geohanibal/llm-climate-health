# Speaking script: meeting with Thomas, 19 November 2026

> Simple English. One section per slide of `2026-11-19_presentation.pptx`. Read slowly; pause at the full stops.

---

## Slide 1: Progress since 2 November

Thank you for meeting me. I want to show what I did since our meeting on 2 November: regional data, related systems and literature. At the end I want to talk about the registration of my thesis.

---

## Slide 2: Regional dengue data: Thailand and three more countries

First, regional data. I checked if it is possible. OpenDengue has monthly dengue data for every province in Thailand, from 1993 to 2022. Lin showed me the province borders on HDX: 77 provinces, with an open licence. I also found that a new province, Bueng Kan, started in 2011. So I need the same step as Suttirat: merge Bueng Kan with Nong Khai. The province table is now ready. For 2003 to 2022, the same years as in the Suttirat paper, my table has exactly 18,240 province-months, the same number as in their paper. In total, thirty countries in OpenDengue have monthly or weekly data per region. So far I prepared four: Thailand, Lao PDR, Sri Lanka and El Salvador, because there the data is monthly and the borders match the map. The other countries need extra decisions, for example weekly data or borders that changed.

---

## Slide 3: Regional climate and population: my plan

For the climate, I see three options, and I tested them today. Option A: several points in each province. But my test shows it is too expensive: ten points for twenty years cost more than one thousand API calls, so all of Thailand would need about seven days. Option B: one download of the ERA5 monthly grid from Copernicus, and a weighted mean per province, like Lowe and Colón-González. This is the best. Option C: one point per province. This fits in one day. So I want to start with C, and then build B. For population, WorldPop has open data from 2015. For the official Thai registry I did not find a licence. Before 2015 is still open.

---

## Slide 4: Related systems: what they do and how mine differs

Lin told me about DHIS2 and DART, and today I looked at them in more detail. DHIS2 has a climate app and a modelling platform called Chap. They are made for ministries of health and use the country's own DHIS2 data. DART is a dengue forecast system in Viet Nam. Its data part, the DART-Pipeline, is the closest to my work: it downloads climate and population data and aggregates them to districts. But it does not join the case data, it has no lags and it does not handle gaps. It is a command line tool. My system joins cases, climate and population in one table, shows gaps, compares sources, and works with a form and natural language. I will describe this in detail in the related work chapter.

---

## Slide 5: Literature: skills gap and new papers

Last time you asked for a source that researchers lack data skills. The best study I found is a survey by Boylan and colleagues: 262 people in 54 low- and middle-income countries, and about half of them are researchers or data analysts. They report a lack of data science skills. A second study shows the same for public health staff in the US, but these are not researchers. Neither study measures programming alone, and the survey is not representative. So I use them only as support. I also added a fourth paper to the draft: Colón-González and colleagues, dengue in Viet Nam. It shows the same steps. The province borders in Viet Nam changed several times, so they used the 2008 borders for all years. This is the same problem as Bueng Kan in Thailand. The DART-Pipeline paper says that researchers do complex and time-consuming preprocessing steps by hand. This is the main support for my motivation. Next, I want to add a paper about another disease, for example malaria. This would also help for case study 2.

---

## Slide 6: I think I am ready to register

Now the registration. I think I am ready. The system works, the requirements come from papers, and I have a first draft. The regional data, the case studies, the related work and the writing are still to do. I think this is possible in about eight weeks. So I would like to register in the next two weeks. I plan to submit after about eight weeks; the official deadline would be around the end of March. What do you think?

---

## Slide 7: Plan until submission (proposal)

This is my plan until the submission. I plan about two weeks for each part, and I do not count the Christmas break. In the first two weeks of December I finish the regional data. For case study 1, I measure the time for each step, by hand and with my system, and I write down which skills each step needs. Before and after Christmas I do case studies 2 and 3 and the related work. There I also test DART-Pipeline for the climate part, because it is the closest system. In January I write all chapters, so I have a full first draft. At the end of January or in early February I revise and submit. Then the reviews and the colloquium can still happen in the winter semester. The official limit of sixteen weeks stays as a buffer. I think three short meetings are enough, and small questions I can ask by email. Does this plan look realistic to you?

---

## Slide 8: Registration form: title

For the form I also need the title. I have three proposals, each in English and in German, because the thesis will be in German. Which one do you like, or should I change it?

---

## Slide 9: Questions for you

Here are my questions. First, the title, because I need it for the registration. Second, the climate per province: I want to start with option C and later do option B. I start with Thailand, and then I use the same method for the other countries. Third, missing data: my system shows where data is missing, and it can compare with a second source. But it never fills the gaps automatically, also not with data from another source. Another source can count cases differently, so mixing them would hide this from the researcher. The researcher should decide. Is that okay? Fourth, the structure of the thesis: I want to describe the related systems after the requirements chapter, because then I can compare each system with my requirements. And fifth: should I build the regional data for all thirty countries, or are a few examples enough?

---

## Slide 10: Thank you

Thank you very much. My next steps are: register the thesis, build the regional climate and population data, and read the new papers. I will write down what we decided and send it by email to you, Peter and Lin.
