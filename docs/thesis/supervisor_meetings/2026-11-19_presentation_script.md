# პრეზენტაციის სცენარი, 2026-11-19 (Thomas, B1 ინგლისური)

> ემთხვევა `2026-11-19_presentation.pptx`-ის სლაიდებსა და შენიშვნებს (PDF-ვერსია: `2026-11-19_presentation.pdf`).

---

## სლაიდი 1: Progress since 2 November

Thank you for meeting me. I want to show what I did since our meeting on 2 November: regional data, related systems and literature. At the end I want to talk about the registration of my thesis.

(მადლობა, რომ შემხვდით. მინდა გაჩვენოთ, რა გავაკეთე 2 ნოემბრის შეხვედრის შემდეგ: რეგიონული მონაცემები, მსგავსი სისტემები და ლიტერატურა. ბოლოს ჩემი ნაშრომის რეგისტრაციაზე მინდა ვისაუბრო.)

---

## სლაიდი 2: Regional dengue data: Thailand and three more countries

First, regional data. I checked if it is possible. OpenDengue has monthly dengue data for every province in Thailand, from 1993 to 2022. Thirty countries have monthly or weekly regional data. Lin showed me the province borders on HDX: 77 provinces, with an open licence. I also found that a new province, Bueng Kan, started in 2011. So I need the same step as Suttirat: merge Bueng Kan with Nong Khai. The province table is now ready. After merging Bueng Kan into Nong Khai, my table has exactly 18,240 province-months, the same number as in the Suttirat paper. In total, thirty countries in OpenDengue have monthly or weekly data per region, so it is possible for all of them. So far I built four: Thailand, and Lao PDR, Sri Lanka and El Salvador, because there the data is monthly and the borders match the map. The other countries need extra decisions, for example weekly data or borders that changed. Should I do all thirty countries, or are a few examples enough for the thesis?

(პირველი, რეგიონული მონაცემები. შევამოწმე, შესაძლებელია თუ არა. OpenDengue-ს ტაილანდის ყველა პროვინციისთვის თვიური მონაცემები აქვს, 1993-დან 2022-მდე. ოცდაათ ქვეყანას აქვს თვიური ან კვირის რეგიონული მონაცემები. Lin-მა პროვინციების საზღვრები HDX-ზე მაჩვენა: 77 პროვინცია, ღია ლიცენზიით. ასევე აღმოვაჩინე, რომ 2011-ში ახალი პროვინცია, Bueng Kan, გაჩნდა. ამიტომ Suttirat-ის მსგავსი ნაბიჯი მჭირდება: Bueng Kan-ის Nong Khai-სთან გაერთიანება. პროვინციების ცხრილი უკვე მზადაა. Bueng Kan-ის Nong Khai-სთან გაერთიანების შემდეგ ჩემს ცხრილში ზუსტად 18 240 პროვინცია-თვეა, იგივე რიცხვი, რაც Suttirat-ის სტატიაშია. სულ OpenDengue-ში ოცდაათ ქვეყანას აქვს თვიური ან კვირის მონაცემები რეგიონების მიხედვით, ასე რომ, ყველასთვის შესაძლებელია. ჯერ ოთხი ავაწყე: ტაილანდი, ასევე ლაოსი, შრი-ლანკა და სალვადორი, რადგან იქ მონაცემები თვიურია და საზღვრები რუკას ემთხვევა. დანარჩენ ქვეყნებს დამატებითი გადაწყვეტილება სჭირდება, მაგალითად კვირის მონაცემები ან შეცვლილი საზღვრები. ყველა ოცდაათი ქვეყანა გავაკეთო, თუ ნაშრომისთვის რამდენიმე მაგალითი საკმარისია?)

---

## სლაიდი 3: Regional climate and population: my plan

For the climate, I see three options, and I tested them today. Option A: several points in each province. But my test shows it is too expensive: ten points for twenty years cost more than one thousand API calls, so all of Thailand would need about seven days. Option B: one download of the ERA5 monthly grid from Copernicus, and a weighted mean per province, like Lowe and Colón-González. This is the best. Option C: one point per province. This fits in one day. So I want to start with C, and then build B. For population, WorldPop has open data from 2015. Before 2015 is still open.

(კლიმატისთვის სამ ვარიანტს ვხედავ და დღეს გავტესტე. ვარიანტი A: თითო პროვინციაში რამდენიმე წერტილი. მაგრამ ტესტმა აჩვენა, რომ ზედმეტად ძვირია: ათი წერტილი ოცი წლისთვის ათასზე მეტი API-მოთხოვნა ღირს, ასე რომ, მთელ ტაილანდს დაახლოებით შვიდი დღე დასჭირდებოდა. ვარიანტი B: Copernicus-იდან ERA5-ის თვიური ბადის ერთი ჩამოტვირთვა და პროვინციაზე შეწონილი საშუალო, როგორც Lowe-სა და Colón-González-თან. ეს საუკეთესოა. ვარიანტი C: თითო პროვინციაზე ერთი წერტილი. ეს ერთ დღეში ეტევა. ამიტომ მინდა C-თი დავიწყო და მერე B ავაწყო. მოსახლეობისთვის WorldPop-ს 2015-დან ღია მონაცემები აქვს. 2015-მდე ჯერ ღიაა.)

---

## სლაიდი 4: Related systems: what they do and how mine differs

Lin told me about DHIS2 and DART, and today I looked at them in more detail. DHIS2 has a climate app and a modelling platform called Chap. They are made for ministries of health and use the country's own DHIS2 data. DART is a dengue forecast system in Viet Nam. Its data part, the DART-Pipeline, is the closest to my work: it downloads climate and population data and aggregates them to districts. But it does not join the case data, it has no lags and it does not handle gaps. It is a command line tool. My system joins cases, climate and population in one table, shows gaps, compares sources, and works with a form and natural language. I will describe this in detail in the related work chapter.

(Lin-მა DHIS2 და DART მირჩია, და დღეს უფრო დეტალურად ვნახე. DHIS2-ს აქვს კლიმატის აპი და მოდელირების პლატფორმა, სახელად Chap. ისინი ჯანდაცვის სამინისტროებისთვისაა და ქვეყნის საკუთარ DHIS2-ის მონაცემებს იყენებს. DART ვიეტნამში დენგეს პროგნოზის სისტემაა. მისი მონაცემების ნაწილი, DART-Pipeline, ჩემს სამუშაოსთან ყველაზე ახლოსაა: ის კლიმატისა და მოსახლეობის მონაცემებს ჩამოტვირთავს და რაიონებზე აგრეგირებს. მაგრამ შემთხვევების მონაცემებს არ აერთიანებს, lag-ები არ აქვს და ხარვეზებს არ ამუშავებს. ეს ბრძანების სტრიქონის ხელსაწყოა. ჩემი სისტემა შემთხვევებს, კლიმატსა და მოსახლეობას ერთ ცხრილში აერთიანებს, ხარვეზებს აჩვენებს, წყაროებს ადარებს და ფორმითა და ბუნებრივი ენით მუშაობს. ამას დეტალურად მონათესავე ნაშრომების თავში აღვწერ.)

---

## სლაიდი 5: Literature: skills gap and new papers

Last time you said I need a source for the skills gap. I found two studies. They show a lack of data science skills in health. But they do not measure programming alone, so in the draft I write data science skills. I also added a fourth paper to the draft: Colón-González and colleagues, dengue in Viet Nam. It shows the same steps, and they also had to fix changing borders: they froze the borders at 2008. The DART-Pipeline paper says that researchers do complex and time-consuming preprocessing steps by hand. This supports my motivation. Next, I want to add a paper about another disease, for example malaria. This would also help for case study 2.

(გასულ ჯერზე თქვით, რომ უნარების ნაკლებობისთვის წყარო მჭირდება. ორი კვლევა ვიპოვე. ისინი ჯანდაცვაში Data Science-ის უნარების ნაკლებობას აჩვენებს. მაგრამ პროგრამირებას ცალკე არ ზომავს, ამიტომ მონახაზში Data Science-ის უნარებს ვწერ. მონახაზს მეოთხე სტატიაც დავამატე: Colón-González და კოლეგები, დენგე ვიეტნამში. ის იგივე ნაბიჯებს აჩვენებს, და მათაც მოუწიათ ცვალებადი საზღვრების გასწორება: საზღვრები 2008 წელზე „გაყინეს“. DART-Pipeline-ის სტატია წერს, რომ მკვლევრები რთულ და შრომატევად წინასწარ დამუშავებას ხელით აკეთებენ. ეს ჩემს მოტივაციას ამყარებს. შემდეგ მინდა სხვა დაავადების სტატია დავამატო, მაგალითად მალარიაზე. ეს case study 2-ისთვისაც გამოგვადგება.)

---

## სლაიდი 6: I think I am ready to register

Now the registration. I think I am ready. The system works, the requirements come from papers, and I have a first draft. The regional data, the case studies, the related work and the writing are still to do. I think this is possible in about eight weeks. So I would like to register in the next two weeks. I plan to submit after about eight weeks; the official deadline would be around the end of March. What do you think?

(ახლა რეგისტრაცია. მგონი, მზად ვარ. სისტემა მუშაობს, მოთხოვნები სტატიებიდან მოდის და პირველი მონახაზი მაქვს. ჯერ დარჩენილია რეგიონული მონაცემები, case study-ები, მონათესავე ნაშრომები და წერა. მგონი, ეს დაახლოებით რვა კვირაში შესაძლებელია. ამიტომ მინდა მომდევნო ორ კვირაში დავრეგისტრირდე. ჩაბარებას დაახლოებით რვა კვირაში ვგეგმავ; ოფიციალური ბოლო ვადა დაახლოებით მარტის ბოლო იქნება. რას ფიქრობთ?)

---

## სლაიდი 7: Plan until submission (proposal)

This is my plan until the submission. I plan about two weeks for each part, and I do not count the Christmas break. In the first two weeks of December I finish the regional data. For case study 1, I measure the time for each step, by hand and with my system, and I write down which skills each step needs. Before and after Christmas I do case studies 2 and 3 and the related work. There I also test DART-Pipeline for the climate part, because it is the closest system. In January I write all chapters, so I have a full first draft. At the end of January or in early February I revise and submit. Then the reviews and the colloquium can still happen in the winter semester. The official limit of sixteen weeks stays as a buffer. I think three short meetings are enough, and small questions I can ask by email. Does this plan look realistic to you?

(ეს ჩემი გეგმაა ჩაბარებამდე. თითოეულ ნაწილზე დაახლოებით ორ კვირას ვგეგმავ და შობის არდადეგებს არ ვითვლი. დეკემბრის პირველ ორ კვირაში რეგიონულ მონაცემებს დავასრულებ. case study 1-ისთვის თითოეული ნაბიჯის დროს გავზომავ, ხელით და ჩემი სისტემით, და ჩავწერ, რა უნარებს მოითხოვს თითოეული ნაბიჯი. შობამდე და შობის შემდეგ case study 2-სა და 3-ს და მონათესავე ნაშრომებს გავაკეთებ. იქ DART-Pipeline-საც გავტესტავ კლიმატის ნაწილისთვის, რადგან ის ყველაზე ახლო სისტემაა. იანვარში ყველა თავს დავწერ, ასე რომ, სრული პირველი მონახაზი მექნება. იანვრის ბოლოს ან თებერვლის დასაწყისში გადავამუშავებ და ჩავაბარებ. მაშინ შეფასება და კოლოკვიუმი ჯერ კიდევ ზამთრის სემესტრში მოხდება. თექვსმეტკვირიანი ოფიციალური ლიმიტი სარეზერვოდ რჩება. მგონი, სამი მოკლე შეხვედრა საკმარისია, პატარა კითხვებს კი მეილით დაგისვამთ. ეს გეგმა რეალისტურად გეჩვენებათ?)

---

## სლაიდი 8: Registration form: examiners and title

For the form I need two things. First, the examiners. The rule says one examiner must be from category a or b. On the list, Peter is in category a and you are in category c. Who should be the first and who the second examiner? Second, the title. I have three proposals. Which one do you like, or should I change it?

(ფორმისთვის ორი რამ მჭირდება. პირველი, შემფასებლები. წესის მიხედვით, ერთი შემფასებელი კატეგორია a-დან ან b-დან უნდა იყოს. სიაში Peter კატეგორია a-შია, თქვენ კი კატეგორია c-ში. ვინ უნდა იყოს პირველი და ვინ მეორე შემფასებელი? მეორე, სათაური. სამი შეთავაზება მაქვს. რომელი მოგწონთ, თუ შევცვალო?)

---

## სლაიდი 9: Thesis format: what I found, what I ask

About the format. I will write the thesis in German. The examination rules allow German or English. I did not find rules for the length, the citation style or a template. Do you have a template or a page number in mind? Also, only the PDF goes to the examiners, not the code. Is it okay if I put a link to GitHub or Zenodo in the thesis?

(ფორმატის შესახებ. ნაშრომს გერმანულად დავწერ. საგამოცდო წესები გერმანულსაც და ინგლისურსაც უშვებს. მოცულობის, ციტირების სტილისა და შაბლონის წესები ვერ ვიპოვე. გაქვთ შაბლონი ან გვერდების რაოდენობა მხედველობაში? ასევე, შემფასებლებთან მხოლოდ PDF მიდის და არა კოდი. მისაღებია, თუ ნაშრომში GitHub-ის ან Zenodo-ს ბმულს ჩავსვამ?)

---

## სლაიდი 10: Questions for you

Here are all my questions together. If we do not have time for all of them, the first four are the most important for the registration. The last one is new: should I build the regional data for all thirty countries, or are a few examples enough?

(აქ ყველა ჩემი კითხვაა ერთად. თუ ყველასთვის დრო არ გვექნება, პირველი ოთხი რეგისტრაციისთვის ყველაზე მნიშვნელოვანია. ბოლო კითხვა ახალია: რეგიონული მონაცემები ყველა ოცდაათი ქვეყნისთვის ავაწყო, თუ რამდენიმე მაგალითი საკმარისია?)

---

## სლაიდი 11: Thank you

Thank you very much. My next steps are: register the thesis, finish the province table, and read the new papers. I will write down what we decided and send it by email to you, Peter and Lin.

(დიდი მადლობა. ჩემი შემდეგი ნაბიჯებია: ნაშრომის რეგისტრაცია, პროვინციების ცხრილის დასრულება და ახალი სტატიების წაკითხვა. რაც გადავწყვიტეთ, ჩავიწერ და მეილით გამოგიგზავნით თქვენ, Peter-სა და Lin-ს.)
