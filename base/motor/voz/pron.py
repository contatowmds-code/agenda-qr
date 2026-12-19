# DICIONÁRIO DE PRONÚNCIA (regra do dono, 19/11/2026): a voz lê sigla como palavra (IBGE vira "ibigui").
# Aplicado só na FALA (say_of); a legenda continua mostrando a sigla. Acrescente aqui toda sigla/palavra nova.
import re
PRON = {
 'IBGE':'i bê jê é','PIB':'pê i bê','IDH':'i dê agá','CEP':'cê é pê','UF':'u éfe','BR':'bê érre',
 'CNPJ':'cê ene pê jota','CPF':'cê pê éfe','MEI':'mê i','SUS':'sus','ONU':'ônu','UTI':'u tê i',
 'DNIT':'dênit','INSS':'i ene esse esse','IPTU':'i pê tê u','ICMS':'i cê ême esse','FM':'éfe ême',
 'TV':'tê vê','USP':'u esse pê','UFAC':'ufáqui','UFMT':'u éfe ême tê','UFSC':'u éfe esse cê',
 'UFRGS':'u éfe érre jê esse','UFPR':'u éfe pê érre','UFMG':'u éfe ême jê','IBAMA':'ibama','OSM':'ôu ésse ême',
 'EUA':'e u á','GPS':'jê pê esse','DF':'dê éfe','SP':'esse pê','RJ':'érre jota','MG':'ême jê','SC':'esse cê',
 'RS':'érre esse','PR':'pê érre','MT':'ême tê','AC':'á cê','CTG':'cê tê jê','IPHAN':'ifan','FUNAI':'funai',
 'comando':'comândo','Comando':'Comândo',  # a voz lia "comendo" (dono, 03/12/2026)
 'km²':'quilômetros quadrados','km':'quilômetros','m²':'metros quadrados','%':'por cento',
}
def aplicar(t):
    for k in sorted(PRON,key=len,reverse=True):
        pat=r'(?<![\w])'+re.escape(k)+r'(?![\w])' if k[-1].isalnum() else re.escape(k)
        t=re.sub(pat,PRON[k],t)
    return t
