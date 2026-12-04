###############################################################################
#  DemandaRegadio.py
#
# Cálculo de necesidades de agua y demanda energética de regadíos asociados
# a una masa de agua.
#
##############################################################################

import numpy as np
import pandas as pd
###############################################################################
# VARIABLES GLOBALES
###############################################################################
#Se supone que estas variables no cambiarían

rho_agua = 1000      # [kg/m3]
g = 9.81          # [m/s2]
conversor_bar_mca = 10.197       # [m.c.a./bar]
conversor_J_KWh = 3.6e6   # [J/kWh]

#Estas variables en un escenario idilico y pastoril deberían de ser variables, pero vamos a mantenerla constante para la diputación

eta_riego= 0.85 # pérdidas de agua por fugas, evaporación e hierbas varias, será función de las lluvias, lo nuevo que sea la isntalación....Cisco importante
eta_bombeo= 0.75 #depende del regimen de funcionameinto de la bomba, se podría modelar una bomba y cruzar la curva.
perdida_carga_m_km=5.0 # esta variable depende del caudal y del diametro, no tenemos tubería como tal
# supongo esta constante y cuando funcione todo luego ya Dios proveera. Para Avila lo dejaria así, para paper Canaria hay que verlo
# sustituir por una función que lo calcule¿?

###############################################################################
# EXPORTAR RESULTADOS A EXCEL-GPT
###############################################################################

def exportar_resultados_excel(Demanda, nombre_archivo="Resultados_Demanda_Regadio.xlsx"):

    meses = [
        "Enero", "Febrero", "Marzo", "Abril",
        "Mayo", "Junio", "Julio", "Agosto",
        "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ]


    ###########################################################################
    # 1. RESUMEN GLOBAL
    ###########################################################################

    resumen = {

        "Parametro": [
            "Numero de plantaciones",
            "Superficie total [m2]",
            "Superficie total [ha]",
            "Volumen neto anual [m3]",
            "Volumen bruto anual [m3]",
            "Energia anual [kWh]",
            "Energia anual [MWh]"
        ],

        "Valor": [
            Demanda["numero_plantaciones"],
            Demanda["superficie_total"],
            Demanda["superficie_total"] / 10000,
            Demanda["volumen_neto_anual"],
            Demanda["volumen_bruto_anual"],
            Demanda["energia_anual"],
            Demanda["energia_anual"] / 1000
        ]
    }

    df_resumen = pd.DataFrame(resumen)


    ###########################################################################
    # 2. RESULTADOS MENSUALES TOTALES
    ###########################################################################

    resultados_mensuales = {

        "Mes":
            meses,

        "Volumen_neto_m3":
            Demanda["volumen_neto_mensual"],

        "Volumen_bruto_m3":
            Demanda["volumen_bruto_mensual"],

        "Energia_kWh":
            Demanda["energia_mensual"],

        "Energia_MWh":
            np.array(Demanda["energia_mensual"]) / 1000
    }

    df_mensual = pd.DataFrame(
        resultados_mensuales
    )


    ###########################################################################
    # 3. RESULTADOS DE CADA REGADÍO
    ###########################################################################

    lista_regadios = []

    for i in range(0, len(Demanda["detalle_regadio"])):

        regadio = Demanda["detalle_regadio"][i]

        fila = {

            "Regadio":
                i + 1,

            "Cultivo":
                regadio["cultivo"],

            "Superficie_m2":
                regadio["area"],

            "Superficie_ha":
                regadio["area"] / 10000,

            "Necesidad_riego_mm":
                regadio["necesidad_riego_anual"],

            "Volumen_neto_anual_m3":
                regadio["volumen_neto_anual"],

            "Volumen_bruto_anual_m3":
                regadio["volumen_bruto_anual"],

            "Diferencia_cota_m":
                regadio["diferencia_cota"],

            "Distancia_m":
                regadio["distancia"],

            "Presion_bar":
                regadio["presion"],

            "Altura_presion_mca":
                regadio["altura_presion"],

            "Perdidas_carga_mca":
                regadio["perdidas_carga"],

            "Altura_manometrica_mca":
                regadio["altura_manometrica"],

            "Energia_anual_kWh":
                regadio["energia_anual"],

            "Energia_anual_MWh":
                regadio["energia_anual"] / 1000
        }

        lista_regadios.append(
            fila
        )


    df_regadios = pd.DataFrame(
        lista_regadios
    )


    ###########################################################################
    # 4. RESULTADOS MENSUALES DE CADA REGADÍO
    ###########################################################################

    lista_mensual_regadios = []


    for i in range(0, len(Demanda["detalle_regadio"])):

        regadio = Demanda["detalle_regadio"][i]


        for j in range(0, 12):

            fila = {

                "Regadio":
                    i + 1,

                "Cultivo":
                    regadio["cultivo"],

                "Mes":
                    meses[j],

                "Volumen_neto_m3":
                    regadio["volumen_neto_mensual"][j],

                "Volumen_bruto_m3":
                    regadio["volumen_bruto_mensual"][j],

                "Energia_kWh":
                    regadio["energia_mensual"][j],

                "Energia_MWh":
                    regadio["energia_mensual"][j] / 1000
            }

            lista_mensual_regadios.append(
                fila
            )


    df_mensual_regadios = pd.DataFrame(
        lista_mensual_regadios
    )


    ###########################################################################
    # 5. EXPORTAR EXCEL
    ###########################################################################

    with pd.ExcelWriter(nombre_archivo) as writer:

        df_resumen.to_excel(
            writer,
            sheet_name="Resumen",
            index=False
        )

        df_mensual.to_excel(
            writer,
            sheet_name="Mensual_total",
            index=False
        )

        df_regadios.to_excel(
            writer,
            sheet_name="Regadios",
            index=False
        )

        df_mensual_regadios.to_excel(
            writer,
            sheet_name="Mensual_regadios",
            index=False
        )


    print(
        "Resultados exportados a:",
        nombre_archivo
    )


###############################################################################
# DEMANDA DE UNA PLANTACIÓN
###############################################################################

def calcular_demanda_plantacion(regadios, cultivos):
    """
    Calcula la demanda hídrica y energética de un regadio.
    Asuminmos que cada tierra solo tiene un cultivo

    """
    #saco lso datos de cada regadio
    cultivo = str(regadios["cultivo"]).upper() #metro el upper apra que lo pase a mayusculas porque en origen viene asi para evitar que se nos cuelen minusculas
#    print(cultivo)
    
    area = regadios["area"]
    diferencia_cota = regadios["diferencia_cota"]
    distancia_m = regadios["distancia"]
    presion_bar = regadios["presion"]

    #saco lso datos de cada cultivo
    datos_cultivo = cultivos[cultivo]
    necesidad_riego_anual = datos_cultivo["necesidad_riego_anual"]
    perfil_riego = np.array( datos_cultivo["perfil_riego"])

#    print(datos_cultivo)
    
    #hay que tener cuidado con las unidades.
    
    # 1 mm en 1 m2 = 1 litro // V [m3] = Area [m2] * riego [mm] / 1000

    volumen_neto_anual = (area* necesidad_riego_anual)  / 1000 # el neto es el que se necesita en tierra
    volumen_bruto_anual = volumen_neto_anual/ eta_riego # el bruto es el que tiene que mover la bomba, es el neto + mermas

    #Por meses
    volumen_neto_mensual = volumen_neto_anual * perfil_riego
    volumen_bruto_mensual = volumen_bruto_anual* perfil_riego
    
    #!!!!!!ALTURA MANOMÉTRICA DE LA BOMBA.

    altura_presion = presion_bar * conversor_bar_mca
  
    altura_perdidas_carga = (distancia_m/ 1000)* perdida_carga_m_km # Esto habrá que tocarlo para paper Canarias, para Diputación aceptamos pulpo como animal de compañia
   
    # diferencia_cota =cota_regadio - cota_masa_agua.  Negativa ayuda al bombeo.

    altura_manometrica= diferencia_cota + altura_presion + altura_perdidas_carga 
   
    altura_manometrica = max(0, altura_manometrica) # La bomba no puede tener una altura requerida negativa.

    # E [kWh] = rho [kg/m3] * g [m/s2] * V [m3] * H[m]/ (eta*3600)

    energia_anual = (rho_agua* g * volumen_bruto_anual * altura_manometrica)/(eta_bombeo* conversor_J_KWh)

    energia_mensual = (rho_agua* g * volumen_bruto_mensual * altura_manometrica)/(eta_bombeo* conversor_J_KWh)


    Resultados={

        "cultivo": cultivo,
        "area":area,
        "necesidad_riego_anual": necesidad_riego_anual,
        "perfil_riego": perfil_riego.tolist(),
        "volumen_neto_anual": volumen_neto_anual,
        "volumen_bruto_anual": volumen_bruto_anual,
        "volumen_neto_mensual": volumen_neto_mensual.tolist(),
        "volumen_bruto_mensual": volumen_bruto_mensual.tolist(),
        "diferencia_cota": diferencia_cota,
        "distancia":distancia_m,
        "presion": presion_bar,
        "altura_presion":altura_presion,
        "perdidas_carga": altura_perdidas_carga,
        "altura_manometrica": altura_manometrica,
        "energia_anual": energia_anual,
        "energia_mensual": energia_mensual.tolist()}

    return Resultados


###############################################################################
# DEMANDA TOTAL DE TODOS LOS REGADÍOS SELECCIONADOS
###############################################################################

def main(dataGIS,cultivos):
    """
    Calcula la demanda hídrica y energética conjunta de todos los regadíos
    seleccionados desde el GIS.

    """
    regadios = dataGIS["regadiosSeleccionados" ] #saco los datos de las tierras que hay en el dataGIS
 
    detalle_regadio = []
    superficie_total = 0 #[m2]
    volumen_neto_anual = 0 #[m3]
    volumen_bruto_anual= 0 #[m3]
    energia_anual = 0 # [kWh]

    volumen_neto_mensual = np.zeros(12)
    volumen_bruto_mensual = np.zeros(12)
    energia_mensual = np.zeros(12)



    for i in range(0, len(regadios)):

            
        resultado = calcular_demanda_plantacion(regadios[i], cultivos)
    
        detalle_regadio.append(resultado) #voy metiendo en una lista todos los calculos de cada tierra por separado, por si nos interesa despues mostrarlo
    
    
        superficie_total =superficie_total + resultado["area"]
    
        volumen_neto_anual = volumen_neto_anual + resultado["volumen_neto_anual"]
        volumen_bruto_anual = volumen_bruto_anual + resultado["volumen_bruto_anual"]
        energia_anual =  energia_anual + resultado["energia_anual"]
        volumen_neto_mensual = volumen_neto_mensual  + np.array(resultado["volumen_neto_mensual"])    
        volumen_bruto_mensual =  volumen_bruto_mensual + np.array(resultado["volumen_bruto_mensual"])
        energia_mensual = energia_mensual + np.array(resultado["energia_mensual"])
        
    

    Diccionario_resultado = {

        "numero_plantaciones": len(regadios),
        "superficie_total": superficie_total,
        "volumen_neto_anual": volumen_neto_anual,
        "volumen_bruto_anual":volumen_bruto_anual,
        "volumen_neto_mensual":volumen_neto_mensual.tolist(),
        "volumen_bruto_mensual": volumen_bruto_mensual.tolist(),
        "energia_anual": energia_anual,
        "energia_mensual": energia_mensual.tolist(),
        "detalle_regadio": detalle_regadio}

    return  Diccionario_resultado


if __name__ == "__main__":


###########################################################################
# DATOS DE ENTRADA, ESTO TIENE QUE VENIR DEL GIS, EXCEL O HIERBA SIMILAR
###########################################################################
    
    #estructura apsada por Gustavo día 5 de Octubre (viaje a Pamplona)

    dataGIS={'fechaInicio': '06/10/2026', 'fechaFin': '21/10/2026', 
            'numPaneles': '10', 'orientacion': '0', 'inclinacion': '23', 
            'panel': {'A_c': '0.662', 'BIPV': 'Y', 'ISC_Rear': '2.03', 'Ipmax': '9.6425', 'Isc': '10.15', 
                    'Long Side': '2.024', 'Manufacturer': 'LG Electronics Inc.', 'Model Number': 'Bi_LG390N2T-A5', 
                    'NOCT': '45', 'N_p': '1', 'N_s': '72', 'PTC': '390', 
                    'Pmax': '390', 'Prear_max': '78', 'Short Side': '1.024', 
                    'Tc_isc': '0.03', 'Tc_pmax': '-0.36', 'Tc_voc': '-0.27', 
                    'Technology': 'Mono-c-Si', 'Voc': '49.2', 'Vpmax': '46.74'}, 
            'longitud': -4.757772515867913, 'latitud': 40.96683405002162, 'area': 12975.0675, 
            'modeloSeleccionado': 'Modelo_energetico', 'horaDelAnio': 189, 
            'regadiosSeleccionados': [{'area': 182500, 'cultivo': 'TRITICALE', 'diferencia_cota': -10, 'distancia': 1595.1873033541046, 'presion': 5}, 
                                    {'area': 132300, 'cultivo': 'PATATA', 'diferencia_cota': -5, 'distancia': 944.5866110889918, 'presion': 8}, 
                                    {'area': 43600, 'cultivo': 'CEBADA', 'diferencia_cota': 1, 'distancia': 615.7460631814483, 'presion': 5}, 
                                    {'area': 73600, 'cultivo': 'PATATA', 'diferencia_cota': -13, 'distancia': 1050.0482727492818, 'presion': 6}]}
    
    #DUDA el signo de diferencia de cota negativo, significa que la plantación esta por debajo de la masa de agua o al revés¿?
    # se considera que es plantación-balsa, pro eso si es negativo esta por debajo, y la energái de bombeo será menor
    
    #aquí debería existir una funcion que lo que haga sea sacar de la base de datos de cultivos los datos de los cultivos que vengan en el dataGIS
    #Esa función lo que debería devolver sería un diccionario organizado por cultivos


    cultivos = { #Datos inventados
    
        "PATATA": {
            "necesidad_riego_anual": 450, #mm
            "perfil_riego": [0.00, 0.00, 0.00, 0.00, 0.10, 0.22, 0.30, 0.28, 0.10, 0.00, 0.00, 0.00],
            "perfil_riego_horario": [0, 0, 0, 0, 0 , 0, 0, 0,0, 0, 0.25, 0, 0,  0.25, 0, 0.25, 0, 0,0.25, 0,0, 0,0, 0 ]},
    
        "CEBADA": {
            "necesidad_riego_anual": 250,
            "perfil_riego": [0.00, 0.00, 0.00, 0.20, 0.35, 0.30, 0.15, 0.00,0.00, 0.00, 0.00, 0.00],
            "perfil_riego_horario": [0, 0, 0, 0, 0 , 0, 0, 0,0, 0, 0.25, 0, 0,  0.25, 0, 0.25, 0, 0,0.25, 0,0, 0,0, 0 ]},   
                
        "TRITICALE": { 
            "necesidad_riego_anual": 260,
            "perfil_riego": [0.00, 0.00, 0.00, 0.18, 0.32, 0.30, 0.20, 0.00, 0.00, 0.00, 0.00, 0.00 ],
            "perfil_riego_horario": [0, 0, 0, 0, 0 , 0, 0, 0,0, 0, 0.25, 0, 0,  0.25, 0, 0.25, 0, 0,0.25, 0,0, 0,0, 0 ]}
        }
       

    Demanda = main(dataGIS, cultivos)
    exportar_resultados_excel(Demanda)

    ###############################################################################
    #  RESULTADOS-GPT
    ###############################################################################
    
    print("\n")
    print("============================================================")
    print("           RESULTADOS GLOBALES DE DEMANDA DE RIEGO")
    print("============================================================")
    
    
    print(
        "Número de plantaciones:",
        Demanda["numero_plantaciones"]
    )
    
    
    print(
        "Superficie total [ha]:",
        round(Demanda["superficie_total"] / 10000, 2)
    )
    
    
    print(
        "Volumen neto anual [m3/año]:",
        round(Demanda["volumen_neto_anual"], 2)
    )
    
    
    print(
        "Volumen bruto anual [m3/año]:",
        round(Demanda["volumen_bruto_anual"], 2)
    )
    
    
    print(
        "Demanda energética anual [kWh/año]:",
        round(Demanda["energia_anual"], 2)
    )
    
    
    print(
        "Demanda energética anual [MWh/año]:",
        round(Demanda["energia_anual"] / 1000, 2)
    )
    
    
    
    ###############################################################################
    # RESULTADOS MENSUALES
    ###############################################################################
    
    meses = [
        "Enero",
        "Febrero",
        "Marzo",
        "Abril",
        "Mayo",
        "Junio",
        "Julio",
        "Agosto",
        "Septiembre",
        "Octubre",
        "Noviembre",
        "Diciembre"
    ]
    
    
    print("\n")
    print("============================================================")
    print("             RESULTADOS MENSUALES")
    print("============================================================")
    
    
    for i in range(0, 12):
    
        print(
            meses[i],
            "| V neto:",
            round(Demanda["volumen_neto_mensual"][i], 2),
            "m3",
            "| V bruto:",
            round(Demanda["volumen_bruto_mensual"][i], 2),
            "m3",
            "| Energía:",
            round(Demanda["energia_mensual"][i], 2),
            "kWh",
            "|",
            round(Demanda["energia_mensual"][i] / 1000, 2),
            "MWh"
        )
    
    
    
    ###############################################################################
    # RESULTADOS POR REGADÍO
    ###############################################################################
    
    print("\n")
    print("============================================================")
    print("             DETALLE POR REGADÍO")
    print("============================================================")
    
    
    for i in range(0, len(Demanda["detalle_regadio"])):
    
        regadio = Demanda["detalle_regadio"][i]
    
        print("\n")
        print("------------------------------------------------------------")
        print("REGADÍO", i + 1)
        print("------------------------------------------------------------")
    
        print(
            "Cultivo:",
            regadio["cultivo"]
        )
    
        print(
            "Superficie [ha]:",
            round(regadio["area"] / 10000, 2)
        )
    
        print(
            "Necesidad de riego anual [mm]:",
            round(regadio["necesidad_riego_anual"], 2)
        )
    
        print(
            "Volumen neto anual [m3]:",
            round(regadio["volumen_neto_anual"], 2)
        )
    
        print(
            "Volumen bruto anual [m3]:",
            round(regadio["volumen_bruto_anual"], 2)
        )
    
        print(
            "Diferencia de cota [m]:",
            round(regadio["diferencia_cota"], 2)
        )
    
        print(
            "Distancia [m]:",
            round(regadio["distancia"], 2)
        )
    
        print(
            "Presión [bar]:",
            round(regadio["presion"], 2)
        )
    
        print(
            "Altura equivalente de presión [m.c.a.]:",
            round(regadio["altura_presion"], 2)
        )
    
        print(
            "Pérdidas de carga [m.c.a.]:",
            round(regadio["perdidas_carga"], 2)
        )
    
        print(
            "Altura manométrica total [m.c.a.]:",
            round(regadio["altura_manometrica"], 2)
        )
    
        print(
            "Demanda energética anual [kWh]:",
            round(regadio["energia_anual"], 2)
        )
    
        print(
            "Demanda energética anual [MWh]:",
            round(regadio["energia_anual"] / 1000, 2)
        )
          


