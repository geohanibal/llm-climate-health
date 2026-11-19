# პრეზენტაციის სცენარი, 2026-11-19 (Thomas, B1 ინგლისური)

> ემთხვევა `2026-11-19_presentation.pptx`-ის სლაიდებსა და შენიშვნებს (PDF-ვერსია: `2026-11-19_presentation.pdf`).

---

## სლაიდი 1: Progress since 2 November

Thank you for meeting me. I want to show what I did since our meeting on 2 November: regional data, related systems and literature. At the end I want to talk about the registration of my thesis.

(მადლობა, რომ შემხვდით. მინდა გაჩვენოთ, რა გავაკეთე 2 ნოემბრის შეხვედრის შემდეგ: რეგიონული მონაცემები, მსგავსი სისტემები და ლიტერატურა. ბოლოს ჩემი ნაშრომის რეგისტრაციაზე მინდა ვისაუბრო.)

---

## სლაიდი 2: Regional dengue data: Thailand and three more countries

First, regional data. I checked if it is possible. OpenDengue has monthly dengue data for every province in Thailand, from 1993 to 2022. Lin showed me the province borders on HDX: 77 provinces, with an open licence. I also found that a new province, Bueng Kan, started in 2011. So I need the same step as Suttirat: merge Bueng Kan with Nong Khai. The province table is now ready. For 2003 to 2022, the same years as in the Suttirat paper, my table has exactly 18,240 province-months, the same number as in their paper. In total, thirty countries in OpenDengue have monthly or weekly data per region. So far I prepared four: Thailand, Lao PDR, Sri Lanka and El Salvador, because there the data is monthly and the borders match the map. The other countries need extra decisions, for example weekly data or borders that changed.

(პირველი, რეგიონული მონაცემები. შევამოწმე, შესაძლებელია თუ არა. OpenDengue-ს ტაილანდის ყველა პროვინციისთვის თვიური მონაცემები აქვს, 1993-დან 2022-მდე. Lin-მა პროვინციების საზღვრები HDX-ზე მაჩვენა: 77 პროვინცია, ღია ლიცენზიით. ასევე აღმოვაჩინე, რომ 2011-ში ახალი პროვინცია, Bueng Kan, გაჩნდა. ამიტომ Suttirat-ის მსგავსი ნაბიჯი მჭირდება: Bueng Kan-ის Nong Khai-სთან გაერთიანება. პროვინციების ცხრილი უკვე მზადაა. 2003-დან 2022-მდე, იმავე წლებისთვის, რაც Suttirat-ის სტატიაშია, ჩემს ცხრილში ზუსტად 18 240 პროვინცია-თვეა, იგივე რიცხვი, რაც მათ სტატიაში. სულ OpenDengue-ში ოცდაათ ქვეყანას აქვს თვიური ან კვირის მონაცემები რეგიონების მიხედვით. ჯერ ოთხი ავაწყე: ტაილანდი, ასევე ლაოსი, შრი-ლანკა და სალვადორი, რადგან იქ მონაცემები თვიურია და საზღვრები რუკას ემთხვევა. დანარჩენ ქვეყნებს დამატებითი გადაწყვეტილება სჭირდება, მაგალითად კვირის მონაცემები ან შეცვლილი საზღვრები.)

---

## სლაიდი 3: Regional climate and population: my plan

For the climate, I see three options, and I tested them today. Option A: several points in each province. But my test shows it is too expensive: ten points for twenty years cost more than one thousand API calls, so all of Thailand would need about seven days. Option B: one download of the ERA5 monthly grid from Copernicus, and a weighted mean per province, like Lowe and Colón-González. This is the best. Option C: one point per province. This fits in one day. So I want to start with C, and then build B. For population, WorldPop has open data from 2015. For the official Thai registry I did not find a licence. Before 2015 is still open.

(კლიმატისთვის სამ ვარიანტს ვხედავ და დღეს გავტესტე. ვარიანტი A: თითო პროვინციაში რამდენიმე წერტილი. მაგრამ ტესტმა აჩვენა, რომ ზედმეტად ძვირია: ათი წერტილი ოცი წლისთვის ათასზე მეტი API-მოთხოვნა ღირს, ასე რომ, მთელ ტაილანდს დაახლოებით შვიდი დღე დასჭირდებოდა. ვარიანტი B: Copernicus-იდან ERA5-ის თვიური ბადის ერთი ჩამოტვირთვა და პროვინციაზე შეწონილი საშუალო, როგორც Lowe-სა და Colón-González-თან. ეს საუკეთესოა. ვარიანტი C: თითო პროვინციაზე ერთი წერტილი. ეს ერთ დღეში ეტევა. ამიტომ მინდა C-თი დავიწყო და მერე B ავაწყო. მოსახლეობისთვის WorldPop-ს 2015-დან ღია მონაცემები აქვს. ტაილანდის ოფიციალური რეესტრის ლიცენზია ვერ ვიპოვე. 2015-მდე ჯერ ღიაა.)

---

## სლაიდი 4: Related systems: what they do and how mine differs

Lin told me about DHIS2 and DART, and today I looked at them in more detail. DHIS2 has a climate app and a modelling platform called Chap. They are made for ministries of health and use the country's own DHIS2 data. DART is a dengue forecast system in Viet Nam. Its data part, the DART-Pipeline, is the closest to my work: it downloads climate and population data and aggregates them to districts. But it does not join the case data, it has no lags and it does not handle gaps. It is a command line tool. My system joins cases, climate and population in one table, shows gaps, compares sources, and works with a form and natural language. I will describe this in detail in the related work chapter.

(Lin-მა DHIS2 და DART მირჩია, და დღეს უფრო დეტალურად ვნახე. DHIS2-ს აქვს კლიმატის აპი და მოდელირების პლატფორმა, სახელად Chap. ისინი ჯანდაცვის სამინისტროებისთვისაა და ქვეყნის საკუთარ DHIS2-ის მონაცემებს იყენებს. DART ვიეტნამში დენგეს პროგნოზის სისტემაა. მისი მონაცემების ნაწილი, DART-Pipeline, ჩემს სამუშაოსთან ყველაზე ახლოსაა: ის კლიმატისა და მოსახლეობის მონაცემებს ჩამოტვირთავს და რაიონებზე აგრეგირებს. მაგრამ შემთხვევების მონაცემებს არ აერთიანებს, lag-ები არ აქვს და ხარვეზებს არ ამუშავებს. ეს ბრძანების სტრიქონის ხელსაწყოა. ჩემი სისტემა შემთხვევებს, კლიმატსა და მოსახლეობას ერთ ცხრილში აერთიანებს, ხარვეზებს აჩვენებს, წყაროებს ადარებს და ფორმითა და ბუნებრივი ენით მუშაობს. ამას დეტალურად მონათესავე ნაშრომების თავში აღვწერ.)

---

## სლაიდი 5: Literature: skills gap and new papers

Last time you asked for a source that researchers lack data skills. The best study I found is a survey by Boylan and colleagues: 262 people in 54 low- and middle-income countries, and about half of them are researchers or data analysts. They report a lack of data science skills. A second study shows the same for public health staff in the US, but these are not researchers. Neither study measures programming alone, and the survey is not representative. So I use them only as support. I also added a fourth paper to the draft: Colón-González and colleagues, dengue in Viet Nam. It shows the same steps. The province borders in Viet Nam changed several times, so they used the 2008 borders for all years. This is the same problem as Bueng Kan in Thailand. The DART-Pipeline paper says that researchers do complex and time-consuming preprocessing steps by hand. This is the main support for my motivation. Next, I want to add a paper about another disease, for example malaria. This would also help for case study 2.

(გასულ ჯერზე წყარო მთხოვეთ იმისთვის, რომ მკვლევრებს მონაცემებთან მუშაობის უნარები აკლიათ. საუკეთესო კვლევა, რაც ვიპოვე, Boylan-ისა და კოლეგების გამოკითხვაა: 262 ადამიანი 54 დაბალი და საშუალო შემოსავლის ქვეყანაში, და მათი დაახლოებით ნახევარი მკვლევარი ან მონაცემთა ანალიტიკოსია. ისინი Data Science-ის უნარების ნაკლებობაზე წერენ. მეორე კვლევა იგივეს აჩვენებს აშშ-ის ჯანდაცვის სამსახურების თანამშრომლებზე, მაგრამ ისინი მკვლევრები არ არიან. ორივე კვლევა პროგრამირებას ცალკე არ ზომავს, და გამოკითხვა არარეპრეზენტატიულია. ამიტომ მათ მხოლოდ დამხმარე წყაროდ ვიყენებ. მონახაზს მეოთხე სტატიაც დავამატე: Colón-González და კოლეგები, დენგე ვიეტნამში. ის იგივე ნაბიჯებს აჩვენებს. ვიეტნამში პროვინციების საზღვრები რამდენჯერმე შეიცვალა, ამიტომ ყველა წლისთვის 2008 წლის საზღვრები გამოიყენეს. ეს იგივე პრობლემაა, რაც ტაილანდში Bueng Kan. DART-Pipeline-ის სტატია წერს, რომ მკვლევრები რთულ და შრომატევად წინასწარ დამუშავებას ხელით აკეთებენ. ეს ჩემი მოტივაციის მთავარი საყრდენია. შემდეგ მინდა სხვა დაავადების სტატია დავამატო, მაგალითად მალარიაზე. ეს case study 2-ისთვისაც გამოგვადგება.)

---

## სლაიდი 6: I think I am ready to register

Now the registration. I think I am ready. The system works, the requirements come from papers, and I have a first draft. The regional data, the case studies, the related work and the writing are still to do. I think this is possible in about eight weeks. So I would like to register in the next two weeks. I plan to submit after about eight weeks; the official deadline would be around the end of March. What do you think?

(ახლა რეგისტრაცია. მგონი, მზად ვარ. სისტემა მუშაობს, მოთხოვნები სტატიებიდან მოდის და პირველი მონახაზი მაქვს. ჯერ დარჩენილია რეგიონული მონაცემები, case study-ები, მონათესავე ნაშრომები და წერა. მგონი, ეს დაახლოებით რვა კვირაში შესაძლებელია. ამიტომ მინდა მომდევნო ორ კვირაში დავრეგისტრირდე. ჩაბარებას დაახლოებით რვა კვირაში ვგეგმავ; ოფიციალური ბოლო ვადა დაახლოებით მარტის ბოლო იქნება. რას ფიქრობთ?)

---

## სლაიდი 7: Plan until submission (proposal)

This is my plan until the submission. I plan about two weeks for each part, and I do not count the Christmas break. In the first two weeks of December I finish the regional data. For case study 1, I measure the time for each step, by hand and with my system, and I write down which skills each step needs. Before and after Christmas I do case studies 2 and 3 and the related work. There I also test DART-Pipeline for the climate part, because it is the closest system. In January I write all chapters, so I have a full first draft. At the end of January or in early February I revise and submit. Then the reviews and the colloquium can still happen in the winter semester. The official limit of sixteen weeks stays as a buffer. I think three short meetings are enough, and small questions I can ask by email. Does this plan look realistic to you?

(ეს ჩემი გეგმაა ჩაბარებამდე. თითოეულ ნაწილზე დაახლოებით ორ კვირას ვგეგმავ და შობის არდადეგებს არ ვითვლი. დეკემბრის პირველ ორ კვირაში რეგიონულ მონაცემებს დავასრულებ. case study 1-ისთვის თითოეული ნაბიჯის დროს გავზომავ, ხელით და ჩემი სისტემით, და ჩავწერ, რა უნარებს მოითხოვს თითოეული ნაბიჯი. შობამდე და შობის შემდეგ case study 2-სა და 3-ს და მონათესავე ნაშრომებს გავაკეთებ. იქ DART-Pipeline-საც გავტესტავ კლიმატის ნაწილისთვის, რადგან ის ყველაზე ახლო სისტემაა. იანვარში ყველა თავს დავწერ, ასე რომ, სრული პირველი მონახაზი მექნება. იანვრის ბოლოს ან თებერვლის დასაწყისში გადავამუშავებ და ჩავაბარებ. მაშინ შეფასება და კოლოკვიუმი ჯერ კიდევ ზამთრის სემესტრში მოხდება. თექვსმეტკვირიანი ოფიციალური ლიმიტი სარეზერვოდ რჩება. მგონი, სამი მოკლე შეხვედრა საკმარისია, პატარა კითხვებს კი მეილით დაგისვამთ. ეს გეგმა რეალისტურად გეჩვენებათ?)

---

## სლაიდი 8: Registration form: title

For the form I also need the title. I have three proposals, each in English and in German, because the thesis will be in German. Which one do you like, or should I change it?

(ფორმისთვის სათაურიც მჭირდება. სამი შეთავაზება მაქვს, თითოეული ინგლისურად და გერმანულად, რადგან ნაშრომი გერმანულად იქნება. რომელი მოგწონთ, თუ შევცვალო?)

---

## სლაიდი 9: Questions for you

Here are my questions. First, the title, because I need it for the registration. Second, the climate per province: I want to start with option C and later do option B. I start with Thailand, and then I use the same method for the other countries. Third, missing data: my system shows where data is missing, and it can compare with a second source. But it never fills the gaps automatically, also not with data from another source. Another source can count cases differently, so mixing them would hide this from the researcher. The researcher should decide. Is that okay? Fourth, the structure of the thesis: I want to describe the related systems after the requirements chapter, because then I can compare each system with my requirements. And fifth: should I build the regional data for all thirty countries, or are a few examples enough?

(აქ ჩემი კითხვებია. პირველი, სათაური, რადგან რეგისტრაციისთვის მჭირდება. მეორე, კლიმატი პროვინციების მიხედვით: მინდა ვარიანტი C-თი დავიწყო და მოგვიანებით ვარიანტი B გავაკეთო. ტაილანდით ვიწყებ, მერე იმავე მეთოდს სხვა ქვეყნებისთვის გამოვიყენებ. მესამე, მონაცემების ხარვეზები: ჩემი სისტემა აჩვენებს, სად აკლია მონაცემები, და მეორე წყაროსთან შედარება შეუძლია. მაგრამ ხარვეზებს ავტომატურად არასდროს ავსებს, არც სხვა წყაროს მონაცემებით. სხვა წყარო შემთხვევებს შეიძლება სხვანაირად ითვლიდეს, ამიტომ შერევა ამას მკვლევარს დაუმალავდა. მკვლევარმა უნდა გადაწყვიტოს. მისაღებია? მეოთხე, ნაშრომის სტრუქტურა: თავი „მსგავსი სისტემები“ მოთხოვნების თავის შემდეგ მინდა. ჯერ ვწერ, რა უნდა შეეძლოს სისტემას, მერე კი თითოეულ არსებულ სისტემას ამ მოთხოვნებთან ვადარებ. და მეხუთე: რეგიონული მონაცემები ყველა ოცდაათი ქვეყნისთვის ავაწყო, თუ რამდენიმე მაგალითი საკმარისია?)

---

## სლაიდი 10: Thank you

Thank you very much. My next steps are: register the thesis, build the regional climate and population data, and read the new papers. I will write down what we decided and send it by email to you, Peter and Lin.

(დიდი მადლობა. ჩემი შემდეგი ნაბიჯებია: ნაშრომის რეგისტრაცია, რეგიონული კლიმატისა და მოსახლეობის მონაცემების აწყობა და ახალი სტატიების წაკითხვა. რაც გადავწყვიტეთ, ჩავიწერ და მეილით გამოგიგზავნით თქვენ, Peter-სა და Lin-ს.)
