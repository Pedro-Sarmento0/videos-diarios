"""30 histórias originais e fictícias (drama, saudade e recomeços).
Cada cena: (cenário, personagens, props, legenda/narração)
  cenários: cozinha_manha cozinha_noite porta_tarde porta_noite porta_manha
  personagens: quem:humor[/humor depois]@x[>x final][!]   quem = mae (senhora) | filha (moça)
               humor = neutro triste feliz brava surpresa alivio ; x entre -1.2 e 1.2 ; ! = chora
  props: mesa0 mesa1 mesa2 (mesa com N xícaras) · papel · aberta (porta aberta)
Para adicionar histórias novas, copie um bloco e mude o texto."""
H=[]
def h(titulo,final,*cenas): H.append(dict(titulo=titulo,final=final,cenas=list(cenas)))
h("A segunda xícara","Para quem você esquentaria o café?",
 ("cozinha_manha","mae:feliz/triste@0","mesa2","Todo dia, às seis, dona Cida servia duas xícaras de café."),
 ("cozinha_noite","mae:triste@0!","mesa2","A segunda sempre esfriava. Era da filha, que saiu batendo a porta há dez anos."),
 ("porta_tarde","mae:triste@-.8 filha:brava/triste@.8","","“Você não precisa mais de mim”, a moça disse. Cida não respondeu."),
 ("porta_noite","mae:surpresa@0!","mesa1 bilhete","Numa terça, achou um bilhete na porta: “O café ainda está quente?”"),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","mesa2 aberta","Ela abriu a porta chorando. — Faz dez anos que eu esquento pra você."))
h("O bilhete na gaveta","Que bilhete você gostaria de achar?",
 ("cozinha_manha","mae:neutro@0","mesa0","Rita procurava a receita de bolo quando a gaveta emperrou."),
 ("cozinha_manha","mae:surpresa@0","bilhete","Atrás do caderno, havia um bilhete dobrado, com a letra do marido."),
 ("cozinha_noite","mae:triste@0!","bilhete","“Se você achou isto, é porque ainda faz o meu bolo preferido.”"),
 ("cozinha_noite","mae:triste/feliz@0!","mesa0 bilhete","Fazia quatro anos que ele tinha ido. O bilhete esperava desde antes."),
 ("cozinha_manha","mae:feliz@0!","mesa1 bolo","Naquela tarde, Rita fez o bolo e pôs um pedaço no prato dele."))
h("A chave debaixo do vaso","Existe um lugar que ainda guarda a sua chave?",
 ("porta_tarde","filha:neutro@0","mala","Júlia voltou à casa da mãe depois de oito anos fora."),
 ("porta_tarde","filha:triste@0","mala","Não tinha avisado. Não sabia se ainda seria bem-vinda."),
 ("porta_tarde","filha:surpresa@0!","flores","Levantou o vaso por hábito. A chave estava lá, no mesmo lugar."),
 ("porta_noite","mae:surpresa@.9 filha:triste@-.8!","aberta","A porta abriu antes de ela girar a chave. A mãe esperava do outro lado."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","aberta flores","— Troquei o vaso, mas nunca a chave. Eu sabia que você voltava."))
h("Domingo às quatro","Quem você poderia visitar neste domingo?",
 ("cozinha_manha","mae:feliz@0","mesa2 bolo","Todo domingo, às quatro, dona Nair arrumava a mesa para as visitas."),
 ("cozinha_noite","mae:triste@0","mesa2","Fazia anos que ninguém aparecia, mas ela dizia que a casa gostava."),
 ("porta_tarde","mae:neutro@-.8 filha:neutro@.8","","Numa tarde, a neta bateu à porta sem ser chamada."),
 ("cozinha_manha","mae:surpresa@-.8 filha:feliz@.8","mesa2 bolo","— Vó, vim ver se a mesa ainda estava posta."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8","mesa2 bolo","Nair sorriu. Naquele domingo, a casa finalmente teve visita."))
h("O vestido guardado","O que você guarda esperando o momento certo?",
 ("cozinha_noite","mae:triste@0","vestido","Lúcia abriu o armário e encontrou o vestido de festa da filha."),
 ("cozinha_noite","mae:neutro@0","vestido","Era o vestido da formatura. A filha nunca chegou a usá-lo."),
 ("porta_tarde","mae:triste@-.8 filha:neutro@.8","","Anos depois, a filha voltou para buscar os documentos antigos."),
 ("porta_noite","mae:triste@-.8! filha:surpresa@.8","vestido","— Mãe, você guardou isso todo esse tempo?"),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","vestido","— Guardei esperando você vestir. A festa pode ser hoje."))
h("A carta que voltou","Qual carta você ainda não enviou?",
 ("porta_tarde","mae:neutro@0","carta","O carteiro entregou uma carta com o carimbo “destinatário ausente”."),
 ("porta_tarde","mae:surpresa@0","carta","Era a carta que Marta escrevera à filha, seis anos antes."),
 ("cozinha_noite","mae:triste@0!","carta","Nunca tinha enviado de novo. Achava que a filha não queria ler."),
 ("cozinha_noite","mae:neutro/triste@0","mesa1 carta","Mas, naquela noite, tomou coragem e escreveu o endereço novo."),
 ("porta_manha","mae:feliz@0!","telefone","Uma semana depois, o telefone tocou. Era a voz dela."))
h("Dois guarda-chuvas","Quem pode precisar do seu segundo guarda-chuva?",
 ("porta_tarde","mae:feliz@0","guardachuva","Dona Elza saía sempre com dois guarda-chuvas, mesmo no sol."),
 ("porta_tarde","mae:neutro@0","guardachuva","Os vizinhos riam. Ela só respondia: “Nunca se sabe quem precisa.”"),
 ("porta_noite","mae:triste@-.8 filha:triste@.8!","","Numa noite de temporal, uma moça tremia no portão, sem abrigo."),
 ("porta_noite","mae:feliz@-.8 filha:surpresa@.8","guardachuva","Elza estendeu o segundo guarda-chuva: — Esse já era seu."),
 ("porta_manha","mae:feliz@-.8 filha:feliz@.8!","mesa2","A moça riu entre lágrimas e ficou para o café."))
h("O relógio parado","O que está parado dentro de você?",
 ("cozinha_manha","mae:neutro@0","","O relógio da cozinha parou às seis, no dia em que o marido partiu."),
 ("cozinha_manha","mae:triste@0!","","Dona Alice nunca trocou a pilha. Trocar era aceitar o tempo andando."),
 ("porta_tarde","mae:triste@-.8 filha:neutro@.8","caixa","A neta chegou com uma pilha nova e um abraço apertado."),
 ("cozinha_noite","mae:triste@-.8 filha:triste@.8","","— Vó, a saudade continua, mesmo com o relógio andando."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8","","Às seis e um, o ponteiro finalmente se mexeu. E Alice respirou."))
h("A receita sem medida","Que cheiro faz você voltar no tempo?",
 ("cozinha_manha","filha:triste@0","","Bia queria refazer o ensopado da avó, mas não havia receita escrita."),
 ("cozinha_manha","filha:neutro@0","bilhete","No caderno, só isto: “um tanto de amor e sal até chorar”."),
 ("cozinha_noite","filha:triste@0!","mesa0 panela","Errou três vezes. Na terceira, chorou diante da panela queimada."),
 ("cozinha_noite","filha:surpresa/feliz@0","mesa1 panela","Na quarta, o cheiro encheu a casa. Era o cheiro da infância."),
 ("cozinha_manha","filha:feliz@0!","mesa2 panela","Bia pôs dois pratos. Um para ela, outro para a saudade."))
h("O pão das cinco","Quem cuidou de você sem pedir nada?",
 ("cozinha_manha","mae:neutro@0","mesa0 pao","Dona Ana fazia pão todo dia às cinco e entregava de graça no bairro."),
 ("cozinha_manha","mae:triste@0","mesa0 pao","Aos poucos, o joelho cansou e as entregas diminuíram."),
 ("porta_tarde","mae:triste@-.8 filha:neutro@.8","","A vizinha bateu: — Dona Ana, o bairro sente falta do seu pão."),
 ("cozinha_noite","mae:surpresa@-.8 filha:feliz@.8","mesa0 pao","Os vizinhos fizeram uma escala para ajudar a amassar e entregar."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8","mesa2 pao","Naquela manhã, a cozinha tinha farinha, riso e gente."))
h("Ligações de terça","Há quanto tempo você não liga?",
 ("cozinha_noite","mae:neutro@0","telefone","Toda terça, às oito, o telefone de dona Neide tocava. Era a filha."),
 ("cozinha_noite","mae:feliz@0","telefone","Eram só cinco minutos, mas ela arrumava o cabelo antes de atender."),
 ("cozinha_manha","mae:triste@0!","","Numa terça, o telefone não tocou. Nem na seguinte."),
 ("porta_tarde","mae:neutro/triste@0","","Neide apertou o casaco e pegou o ônibus até lá, sem avisar."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","aberta","— Mãe? Eu tinha vergonha de ligar. — E eu, saudade, não cobrança."))
h("A foto virada","De que lembrança você anda se escondendo?",
 ("cozinha_manha","mae:triste@0","foto","Sobre o aparador, um porta-retrato estava virado para baixo havia anos."),
 ("cozinha_manha","mae:neutro@0","foto","Era a foto do casamento. Virar era mais fácil do que olhar."),
 ("porta_tarde","mae:neutro@-.8 filha:neutro@.8","","A filha perguntou: — Mãe, por que você nunca fala dele?"),
 ("cozinha_noite","mae:triste@-.8! filha:triste@.8","","— Porque doía. Mas esconder também doía em você."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8!","foto","Juntas, desviraram a foto. E, pela primeira vez, riram lembrando."))
h("O quarto fechado","O que alguém guarda para você?",
 ("porta_noite","mae:triste@0","","Havia um quarto fechado na casa de Teresa, intacto desde que a filha se mudou."),
 ("porta_noite","mae:neutro@0","","Toda semana ela limpava o pó, sem nunca mexer em nada."),
 ("porta_tarde","mae:triste@-.8 filha:neutro@.8","","Quando a filha voltou, parou diante da porta, sem coragem de abrir."),
 ("porta_manha","mae:feliz@-.8 filha:surpresa@.8!","aberta","A mãe abriu. Os livros, o violão, a cama feita: tudo esperava."),
 ("cozinha_noite","mae:feliz@-.8 filha:feliz@.8!","mesa2","— Seu quarto nunca ficou vazio, filha. Só ficou guardado."))
h("O prato a mais","Tem algum lugar vazio na sua mesa?",
 ("cozinha_manha","mae:neutro@0","mesa2","Na ceia, dona Odete pôs um prato a mais, como fazia há três anos."),
 ("cozinha_noite","mae:triste@0","mesa2","A filha estranhava, mas nunca perguntou. Só olhava o prato vazio."),
 ("cozinha_noite","mae:triste@-.8 filha:triste@.8","mesa2","— Mãe, ele não vem. — Eu sei. Só não aprendi a jantar sem ele."),
 ("cozinha_noite","mae:triste@-.8! filha:feliz/triste@.8","mesa2","A filha sentou no lugar vazio: — Então hoje você janta comigo."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8!","mesa2","Odete riu chorando. Era o primeiro jantar de verdade em três anos."))
h("A cadeira da janela","Quem sente a sua falta e não te contou?",
 ("cozinha_manha","mae:neutro@0","","Dona Rosa sentava na cadeira da janela para ver a rua passar."),
 ("cozinha_manha","mae:feliz@0","","Cumprimentava todo mundo, mesmo sem saber o nome de ninguém."),
 ("cozinha_noite","mae:triste@0","","Quando adoeceu, a cadeira ficou vazia. E a rua estranhou."),
 ("porta_tarde","mae:surpresa@-.8 filha:feliz@.8","mesa0 bolo","Uma moça bateu com um bolo: — A rua inteira mandou lembranças."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","mesa2","Rosa descobriu que, para a rua, ela nunca foi uma desconhecida."))
h("O presente atrasado","Quem merece um pedido de desculpas atrasado?",
 ("porta_tarde","mae:neutro@0","caixa","Fazia onze anos que Lourdes guardava um presente embrulhado no armário."),
 ("porta_tarde","mae:triste@0","caixa","Era para o aniversário da filha, no dia em que as duas brigaram."),
 ("porta_noite","mae:triste@-.8 filha:neutro@.8","","Ela enfim ligou e marcou um café. A filha veio desconfiada."),
 ("cozinha_noite","mae:triste@-.8 filha:surpresa@.8","mesa1 caixa","— Está atrasado onze anos. Desculpa por cada um deles."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8!","mesa2","Dentro, uma pulseira. A filha vestiu na hora e abraçou a mãe."))
h("O número que não mudou","Qual ligação você anda adiando?",
 ("cozinha_noite","filha:neutro@0","telefone","Marina guardava o número da mãe no celular, mas nunca ligava."),
 ("cozinha_noite","filha:triste@0","telefone","Brigas bobas viraram meses de silêncio. Depois, anos."),
 ("cozinha_manha","filha:triste/neutro@0!","telefone","Numa madrugada, apertou ligar. Tocou, tocou, tocou."),
 ("porta_tarde","filha:surpresa@0!","telefone","— Marina? Eu nunca troquei de número. Esperei você todo esse tempo."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","mesa2 flores","No domingo, Marina chegou com flores. A mãe chegou com café quente."))
h("A mala atrás da porta","O que você levaria de casa?",
 ("porta_noite","mae:triste@0","mala","Atrás da porta, havia uma mala pronta fazia dois meses."),
 ("porta_noite","mae:neutro@0","mala","Dona Célia ia morar com a filha, mas adiava toda semana."),
 ("cozinha_manha","mae:triste@0","mesa1","Não era a casa que ela temia deixar. Era a memória de cada canto."),
 ("porta_tarde","mae:neutro@-.8 filha:neutro@.8","mala","A filha chegou: — Mãe, leve o que quiser. Eu cuido do resto."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8","mala","Célia levou o vaso, a foto e a cadeira. A casa nova virou sua também."))
h("Sopa de sábado","Com quem você divide a sua panela?",
 ("cozinha_manha","mae:feliz@0","mesa0 panela","Todo sábado, a vó Dalva fazia sopa para a família inteira."),
 ("cozinha_manha","mae:triste@0","mesa0 panela","Com o tempo, a família foi diminuindo, e a panela, sobrando."),
 ("cozinha_noite","mae:triste@0!","mesa1","Numa noite, comeu sozinha e chorou sem fazer barulho."),
 ("porta_tarde","mae:surpresa@-.8 filha:feliz@.8","","No sábado seguinte, a neta chegou: — Vó, a panela é grande demais pra você."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8","mesa2 panela","Dalva serviu dois pratos e entendeu: a sopa nunca foi sobre fome."))
h("A luz da varanda","Existe uma luz acesa esperando por você?",
 ("porta_noite","mae:neutro@0","","Dona Irene deixava a luz da varanda acesa até de madrugada."),
 ("porta_noite","mae:triste@0","","Era para a filha, que saiu de casa dizendo que nunca mais voltaria."),
 ("cozinha_noite","mae:triste@0!","","A conta de luz vinha alta. Mas Irene não apagava."),
 ("porta_noite","mae:surpresa@-.8 filha:triste@.8!","","Numa madrugada, passos na calçada. Alguém parou no portão, indeciso."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","aberta","— Você deixou a luz acesa. — Pra você achar o caminho de casa."))
h("O nome no portão","Que lugar ainda tem o seu nome?",
 ("porta_tarde","mae:neutro@0","","A placa do portão ainda dizia “Casa da família Prado”, de tinta desbotada."),
 ("porta_tarde","mae:triste@0","","A família já tinha se espalhado pelo país. A placa continuava."),
 ("cozinha_noite","mae:neutro@0","mesa0","Dona Laura pensou em tirá-la. Mas, sem ela, a casa seria só uma casa."),
 ("porta_tarde","mae:surpresa@-.8 filha:feliz@.8","","A neta chegou com um pincel e pintou a placa de novo, devagar."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","","— Vó, agora tem tinta fresca. Esta casa vai ter gente de novo."))
h("Dez minutos","Que ligação você anda adiando?",
 ("cozinha_manha","filha:neutro@0","telefone","Carol tinha só dez minutos de almoço e uma ligação perdida da mãe."),
 ("cozinha_manha","filha:triste@0","telefone","Prometeu retornar mais tarde. Mais tarde virou a semana."),
 ("cozinha_noite","filha:triste@0!","","Numa noite, percebeu: a mãe nunca pedia nada. Só dez minutos."),
 ("porta_tarde","filha:neutro@0","mesa0 pao","No dia seguinte, foi até lá sem avisar, com pão e pressa."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","mesa2","Ficaram duas horas. Os dez minutos tinham se multiplicado."))
h("O cheiro de alecrim","Que cheiro te leva para casa?",
 ("cozinha_manha","mae:feliz@0","flores","Dona Vera plantava alecrim na entrada de casa, para perfumar quem chegasse."),
 ("cozinha_manha","mae:neutro@0","flores","Dizia que quem sente o cheiro lembra de alguém querido."),
 ("porta_tarde","filha:neutro@0","flores","Anos depois, a neta passou na rua e sentiu o mesmo cheiro de longe."),
 ("porta_tarde","filha:triste/surpresa@0!","flores","Parou. Era como ouvir a voz da avó chamando para entrar."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","aberta flores","A avó estava lá, regando o vaso: — Eu disse que o cheiro avisaria."))
h("A costura","Quem costurou o seu caminho?",
 ("cozinha_noite","mae:neutro@0","","Dona Nilza costurava a madrugada inteira para pagar o estudo da filha."),
 ("cozinha_noite","mae:triste@0","","Nunca reclamou. Só escondia as mãos doloridas atrás do avental."),
 ("porta_tarde","filha:feliz@0","","A filha se formou e subiu ao palco procurando a mãe na plateia."),
 ("porta_noite","mae:surpresa@-.8 filha:feliz@.8","carta","— Mãe, este diploma tem o seu nome também. Cada ponto está nele."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","","Nilza guardou as agulhas. Naquela noite, dormiu inteira."))
h("O tempo da horta","O que você planta e já quer colher?",
 ("cozinha_manha","mae:feliz@0","","A horta de dona Maria era pequena, mas dava tomate o ano todo."),
 ("cozinha_manha","mae:neutro@0","","Ela dizia que tudo que presta precisa de tempo e de água."),
 ("porta_tarde","mae:triste@-.8 filha:triste@.8","","A neta, ansiosa, queria resultado rápido em tudo na vida."),
 ("cozinha_noite","mae:feliz@-.8 filha:neutro@.8","","— Planta a semente, minha filha. E aprende a esperar sem desistir."),
 ("porta_manha","mae:feliz@-.8 filha:feliz@.8!","","Meses depois, nasceu o primeiro tomate. A neta chorou de alegria."))
h("Música baixinho","Que música mora em você?",
 ("cozinha_noite","mae:feliz@0","","Dona Sônia cantarolava baixinho enquanto lavava a louça."),
 ("cozinha_noite","mae:neutro@0","","Era uma canção sem nome, que ela dizia ter inventado."),
 ("porta_tarde","filha:triste@0","telefone","Quando Sônia foi morar longe, a casa da filha ficou em silêncio demais."),
 ("cozinha_manha","filha:triste/surpresa@0!","","Lavando a louça, a filha percebeu que cantarolava a mesma canção."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","telefone","Ao telefone, cantaram juntas. Distância nenhuma apagou a canção."))
h("O jantar de quinta","Qual jantar você deixou de ir?",
 ("cozinha_noite","mae:feliz@0","mesa2","Toda quinta, mãe e filha jantavam juntas. Era sagrado."),
 ("cozinha_noite","filha:neutro@0","","Com o emprego novo, a filha foi faltando. Primeiro uma quinta, depois todas."),
 ("cozinha_manha","mae:triste@0!","mesa2","A mãe seguia pondo dois pratos, mesmo sabendo da ausência."),
 ("porta_noite","mae:surpresa@-.8 filha:triste@.8","","Numa quinta, a filha apareceu de olhos cansados: — Posso jantar aqui?"),
 ("cozinha_noite","mae:feliz@-.8! filha:feliz@.8!","mesa2","— O prato já estava posto. Sempre esteve."))
h("Mãos de farinha","O que alguém te ensinou com paciência?",
 ("cozinha_manha","mae:feliz@-.8 filha:neutro@.8","mesa0 pao","A avó ensinava a neta a sovar a massa: — Com carinho, não com pressa."),
 ("cozinha_manha","mae:neutro@-.8 filha:triste@.8","mesa0 pao","A neta errava. A massa grudava. Ela quase desistiu."),
 ("cozinha_noite","mae:feliz@-.8 filha:feliz@.8","","— Minhas primeiras massas também eram pedra. Continue."),
 ("porta_tarde","filha:neutro@0","","Anos depois, as mãos da avó tremiam, e foi a neta quem fez o pão."),
 ("cozinha_manha","mae:feliz@-.8! filha:feliz@.8","mesa2 pao","A avó provou e chorou. — Está igual ao meu. Não, está melhor."))
h("O recado na geladeira","Que recado você precisa dizer?",
 ("cozinha_manha","filha:neutro@0","bilhete","Havia um recado na geladeira, com a letra da mãe: “Come direito.”"),
 ("cozinha_manha","filha:triste@0","bilhete","Era o jeito que a mãe tinha de dizer “eu te amo” sem sentir vergonha."),
 ("cozinha_noite","mae:triste@0","","Dona Berta deixava um recado por dia, sem saber se a filha lia."),
 ("cozinha_noite","mae:surpresa@-.8 filha:feliz@.8","bilhete","A filha guardava todos numa caixa. — Mãe, eu leio cada um."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","bilhete","Naquela manhã, o recado novo dizia: “Eu também te amo.”"))
h("A porta aberta","Quem merece uma porta aberta?",
 ("porta_tarde","mae:neutro@0","","Desde que a filha saiu, dona Joana deixava a porta destrancada."),
 ("porta_tarde","mae:triste@0","","Os vizinhos avisavam do risco. Ela dava de ombros."),
 ("cozinha_noite","mae:triste@0!","","— Se ela voltar de noite, não quero que bata. Quero que entre."),
 ("porta_noite","mae:neutro@-.8 filha:triste@.8","aberta","Uma noite, a porta se abriu devagar. Passos hesitantes no corredor."),
 ("porta_manha","mae:feliz@-.8! filha:feliz@.8!","mesa2 aberta","— Mãe? — Eu sabia que você vinha. Senta, o café está quente."))
assert len(H)==30
HISTORIAS=H
