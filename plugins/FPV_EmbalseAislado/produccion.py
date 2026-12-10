import os
import time
from typing import Any

from plugins.FPV_EmbalseAislado.plugins.plugins.Tarifa_entsoe import callentsoe
from plugins.FPV_EmbalseAislado.plugins.plugins.Generacion_solar import callPVGIS, NumMaxPaneles, calcProduccionAnual, Inclinationcorrection, \
    calcProduccionAnualSimplified

from plugins.FPV_EmbalseAislado.plugins.plugins.Curvas import PerformancePanel
from plugins.FPV_EmbalseAislado.plugins.plugins.AnalisisEconomico import Ingreso, Beneficio
from plugins.FPV_EmbalseAislado.plugins.plugins.Rentabilidad import NPV, PeriodoRetornoSimple,TIR
import plugins.FPV_EmbalseAislado.plugins.plugins.VariablesGlobales as vg
import json

import pandas as pd
import plugins.FPV_EmbalseAislado.plugins.plugins.SistemaRefrigeracion as rf
import numpy as np
import plugins.FPV_EmbalseAislado.plugins.plugins.KeyPerformanceIndicators as kpi
'''
    Función para obtener un diccionario con los cultivos seleccionados y para cada cultivo
    su necesidad de riego anual, perfil y perfiel de riego horario
'''
def obtener_cultivos(regadios):
    '''
    cultivos={
        "PATATA":{
            "necesidad_riego_anual": 450,
            "perfil_riego":[0,0,0,0,0.....] #12 meses
            "perfil_riego_horario":[0,0,0,0,0.....] #24 horas
        },
        ....
    }
    '''
    cultivos = {}
    path_base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(path_base,'..', 'BaseDeDatos', 'cultivos_perfil_regadio.csv')
    fichero_cultivos =  pd.read_csv(path, encoding='utf-8', sep=';')
    for index, row in fichero_cultivos.iterrows():
        for i in range (len(regadios)):
            if row['Cultivo'] == regadios[i]['cultivo']:
                necesidad_riego_anual = row['riego']
                perfil_riego = [0,0,0, row['Abr.'], row['May.'], row['Jun.'], row['Jul.'], row['Ago.'], row['Sep.'], row['Oct.'],0 ,0]
                perfil_riego_horario = [row['0'], row['1'], row['2'], row['3'], row['4'], row['5'], row['6'], row['7'], row['8'], row['9'],
                                        row['10'], row['11'], row['12'], row['13'], row['14'], row['15'], row['16'], row['17'], row['18'],
                                        row['19'], row['20'], row['21'], row['22'], row['23']]
                cultivos[row['Cultivo']] ={
                    'necesidad_riego_anual': necesidad_riego_anual,
                    'perfil_riego': perfil_riego,
                    'perfil_riego_horario': perfil_riego_horario
                }
                break
    return cultivos

def MesPeor(Irradiancia, DemMensual, Periodo): #FUNCION NUEVA PARA SABER EL PEOR MES, que es el de dimensionado

    DiasMes = [31,28,31,30,31,30,31,31,30,31,30,31]

    OfertaMes = []

    b = 0

    for j in range(0, Periodo):

        a = b
        b = b + DiasMes[j]*24

        IrradianciaMes = Irradiancia[a:b]

        OfertaMes.append(round(sum(IrradianciaMes)/1000,2))


    Ratio = []

    for i in range(0, len(OfertaMes)):

        if OfertaMes[i] > 0:

            Ratio.append(DemMensual[i]/OfertaMes[i])

        else:

            Ratio.append(0)


    PeorRatio = max(Ratio)

    MesPeor = Ratio.index(PeorRatio)

    return MesPeor, OfertaMes, Ratio


def makeCalcs(data, ModeloSolar, BotonCalculo, tafEnergy, Demanda, cultivos): #FUNCION MODIFICADA PAA METER EL CULTIVO

    country_code='ES' #Variable global por defecto

    ###############################################################################
    # PASO 1: EXTRAER TODOS LOS DATOS QUE VIENEN DEL GIS
    ###############################################################################

    Latitud = float(data['latitud'])   #[º]
    Longitud = float(data['longitud']) #[º]
    SupFVMax = float(data['area'])     #[m2]

    LongitudPanel = float(data['panel']['Long Side']) #[m]
    AnchoPanel = float(data['panel']['Short Side'])   #[m]
    PotPico = float(data['panel']['Pmax'])/1000       #[kW]

    SupPaneles = LongitudPanel * AnchoPanel

    Inclinacion = float(data['inclinacion'])
    Orientacion = float(data['orientacion'])

    TONC = float(data['panel']['NOCT'])

    NumPaneles = float(data['numPaneles'])

    HoraDelAnio = int(data['horaDelAnio'])

    #Para el dimensionado utilizamos el año completo
    FechaInicio = '01/01/2023'
    Fechafinal = '31/12/2023'


    #######################################################################################
    # PASO 2. CALCULAMOS EL NÚMERO MÁXIMO DE PANELES QUE CABEN EN LA MASA DE AGUA
    #######################################################################################

    NumPanelesMax = int(NumMaxPaneles(Latitud, Inclinacion, LongitudPanel, AnchoPanel, SupFVMax))


    ####################################################################################
    # PASO 3. LLAMAMOS A PVGIS
    #######################################################################################

    datosolar = callPVGIS(Latitud, Longitud)


    ####################################################################################
    # PASO 4. CORREGIMOS IRRADIANCIA
    #######################################################################################

    BIPV = data['panel']['BIPV']

    Irradiancia = Inclinationcorrection(datosolar, Inclinacion, Orientacion, Latitud, Longitud, FechaInicio, Fechafinal, BIPV)


    ####################################################################################
    # PASO 5. CALCULAMOS TEMPERATURA DEL PANEL
    #######################################################################################

    TemperaturaRef = rf.Refrigeracion(Irradiancia)
    Temperatura = rf.SinRefrigeracion(Irradiancia, TONC)


    ####################################################################################
    # PASO 6. CALCULAMOS LA PRODUCCIÓN DE UN SOLO PANEL
    #######################################################################################

    NumPanelesPrueba = 1

    if ModeloSolar == 'Modelo_Diodo_Simple':

        EnergiaPanel = calcProduccionAnual(Temperatura, Irradiancia, NumPanelesPrueba, data)
        EnergiaPanelRef = calcProduccionAnual(TemperaturaRef, Irradiancia, NumPanelesPrueba, data)

    elif ModeloSolar == 'Modelo_energetico':

        EnergiaPanel = calcProduccionAnualSimplified(Temperatura, Irradiancia, NumPanelesPrueba, data)
        EnergiaPanelRef = calcProduccionAnualSimplified(TemperaturaRef, Irradiancia, NumPanelesPrueba, data)


    ####################################################################################
    # PASO 7. SACAMOS PRODUCCIÓN MENSUAL DE UN PANEL
    #######################################################################################

    DiasMes = [31,28,31,30,31,30,31,31,30,31,30,31]

    EnergiaPanelMensual = []

    b = 0

    for i in range(0, 12):

        a = b
        b = b + DiasMes[i]*24

        EnergiaMes = EnergiaPanelRef[a:b]

        EnergiaPanelMensual.append(sum(EnergiaMes)) #[kWh]


    ####################################################################################
    # PASO 8. CALCULAMOS EL MES MÁS DESFAVORABLE
    #######################################################################################

    DemMensual = Demanda["energia_mensual"]

    MesCritico, OfertaMes, Ratio = MesPeor(Irradiancia['poa_global'], DemMensual, 12)


    ####################################################################################
    # PASO 9. CALCULAMOS LOS PANELES NECESARIOS EN CADA MES
    #######################################################################################

    PanelesMes = []

    for i in range(0, 12):

        if DemMensual[i] == 0:

            PanelesMes.append(0)

        else:

            NumPanelesMes = int(np.ceil(DemMensual[i]/EnergiaPanelMensual[i]))

            PanelesMes.append(NumPanelesMes)


    ####################################################################################
    # PASO 10. COGEMOS EL MES QUE MÁS PANELES NECESITA
    #######################################################################################

    NumPanelesNecesarios = max(PanelesMes)

    MesCriticoReal = PanelesMes.index(NumPanelesNecesarios)


    ####################################################################################
    # PASO 11. COMPROBAMOS SI CABEN EN LA MASA DE AGUA
    #######################################################################################

    if NumPaneles == -1:

        if NumPanelesNecesarios <= NumPanelesMax:

            NumPaneles = NumPanelesNecesarios
            LimitadoSuperficie = False

        else:

            NumPaneles = NumPanelesMax
            LimitadoSuperficie = True

            print('La superficie de la masa de agua limita el número de paneles')


    else:

        if NumPaneles <= NumPanelesMax:

            NumPaneles = int(NumPaneles)
            LimitadoSuperficie = False

        else:

            NumPaneles = NumPanelesMax
            LimitadoSuperficie = True

            print('El número de paneles introducido supera al máximo permitido')


    ####################################################################################
    # PASO 12. CALCULAMOS PRODUCCIÓN DE LA INSTALACIÓN DEFINITIVA
    #######################################################################################

    if ModeloSolar == 'Modelo_Diodo_Simple':

        EnergiaAnual = calcProduccionAnual(Temperatura, Irradiancia, NumPaneles, data)
        EnergiaAnualRef = calcProduccionAnual(TemperaturaRef, Irradiancia, NumPaneles, data)

    elif ModeloSolar == 'Modelo_energetico':

        EnergiaAnual = calcProduccionAnualSimplified(Temperatura, Irradiancia, NumPaneles, data)
        EnergiaAnualRef = calcProduccionAnualSimplified(TemperaturaRef, Irradiancia, NumPaneles, data)


    ####################################################################################
    # PASO 13. PRODUCCIÓN HORARIA FPV
    #######################################################################################

    EnergiaFVHoraria = np.array(EnergiaAnualRef) #[kWh]


    ####################################################################################
    # PASO 14. CONSTRUIMOS LA DEMANDA HORARIA
    #######################################################################################

    DemandaHoraria = np.zeros(len(EnergiaFVHoraria))

    regadios = Demanda["detalle_regadio"]

    b_mes = 0

    for mes in range(0, 12):

        dias = DiasMes[mes]

        for i in range(0, len(regadios)):

            cultivo = regadios[i]["cultivo"]

            perfil_horario = np.array(cultivos[cultivo]["perfil_riego_horario"])

            #Normalizamos por si no suma exactamente 1
            perfil_horario = perfil_horario / sum(perfil_horario)

            energia_mes = regadios[i]["energia_mensual"][mes]

            energia_dia = energia_mes/dias

            for dia in range(0, dias):

                inicio = b_mes + dia*24
                fin = inicio + 24

                DemandaHoraria[inicio:fin] = DemandaHoraria[inicio:fin] + energia_dia*perfil_horario

        b_mes = b_mes + dias*24


    ####################################################################################
    # PASO 15. BALANCE HORARIO PRODUCCIÓN - DEMANDA
    #######################################################################################

    EnergiaAutoconsumida = np.minimum(EnergiaFVHoraria, DemandaHoraria)

    EnergiaRed = np.maximum(DemandaHoraria - EnergiaFVHoraria, 0)

    EnergiaExcedente = np.maximum(EnergiaFVHoraria - DemandaHoraria, 0)


    ####################################################################################
    # PASO 16. BALANCE ANUAL
    #######################################################################################

    EnergiaDemandaAnual = sum(DemandaHoraria)

    EnergiaFVAnual = sum(EnergiaFVHoraria)

    EnergiaAutoconsumidaAnual = sum(EnergiaAutoconsumida)

    EnergiaRedAnual = sum(EnergiaRed)

    EnergiaExcedenteAnual = sum(EnergiaExcedente)


    ####################################################################################
    # PASO 17. INDICADORES ENERGÉTICOS
    #######################################################################################

    if EnergiaDemandaAnual > 0:

        CoberturaEnergetica = EnergiaFVAnual/EnergiaDemandaAnual*100

        if CoberturaEnergetica > 100:
            CoberturaEnergetica = 100

        Autosuficiencia = EnergiaAutoconsumidaAnual/EnergiaDemandaAnual*100

    else:

        CoberturaEnergetica = 0
        Autosuficiencia = 0


    if EnergiaFVAnual > 0:

        Autoconsumo = EnergiaAutoconsumidaAnual/EnergiaFVAnual*100

    else:

        Autoconsumo = 0


    ###################################################################################
    # PASO 18. CURVAS I-V Y P-V
    #####################################################################################

    IrradianciaPantalla = Irradiancia.reset_index()

    Fecha = IrradianciaPantalla['index'][HoraDelAnio]

    V, I, P = PerformancePanel(IrradianciaPantalla['poa_global'][HoraDelAnio], Temperatura[HoraDelAnio], data)

    V_Ref, I_Ref, P_Ref = PerformancePanel(IrradianciaPantalla['poa_global'][HoraDelAnio], TemperaturaRef[HoraDelAnio], data)


    #######################################################################################
    # PASO 19. CARGAMOS TARIFA ENTSO-E
    #######################################################################################

    if tafEnergy is None:

        TafEnergy = cargar_tarifa_entsoe(FechaInicio, Fechafinal, country_code)

    else:

        TafEnergy = tafEnergy


    #######################################################################################
    # PASO 20. ECONOMÍA
    #######################################################################################

    Tarifa = np.array(TafEnergy)

    #Si por alguna razón tiene más o menos horas ajustamos
    Tarifa = Tarifa[:len(DemandaHoraria)]


    CosteSinFV = sum(DemandaHoraria*Tarifa)

    CosteRed = sum(EnergiaRed*Tarifa)

    AhorroAutoconsumo = sum(EnergiaAutoconsumida*Tarifa)

    IngresoExcedentes = sum(EnergiaExcedente*Tarifa)


    CosteNetoConFV = CosteRed - IngresoExcedentes

    BeneficioEnergetico = CosteSinFV - CosteNetoConFV


    #######################################################################################
    # PASO 21. RENTABILIDAD
    #######################################################################################

    VAN, NPVAhorro, NPVInversion, NPVOM, INVTotal = NPV(BeneficioEnergetico, PotPico, SupPaneles, NumPaneles)

    PR = PeriodoRetornoSimple(VAN)
    print("Beneficio Energetico ", BeneficioEnergetico)
    print("INVTotal ", INVTotal)

    TIR_ = TIR(BeneficioEnergetico, INVTotal)


    #######################################################################################
    # PASO 22. KPI
    #######################################################################################

    CF = kpi.CapacityFactor(NumPaneles, sum(EnergiaAnual)*10**-3, PotPico)

    CFRef = kpi.CapacityFactor(NumPaneles, sum(EnergiaAnualRef)*10**-3, PotPico)


    EmisionesEvitadasAnual, EmisionesEvitadasVidaUtil = kpi.Emisiones(sum(EnergiaAnual))

    EmisionesEvitadasAnualRef, EmisionesEvitadasVidaUtilRef = kpi.Emisiones(sum(EnergiaAnualRef))


    lcoe = kpi.LCOE(sum(EnergiaAnual)*10**-3, NumPaneles, PotPico, vg.PrecioWp_Tierra, vg.CosteOM_Tierra)

    lcoeRef = kpi.LCOE(sum(EnergiaAnualRef)*10**-3, NumPaneles, PotPico, vg.PrecioWp_Flotante, vg.CosteOM_Flotante)


    #######################################################################################
    # PASO 23. RESULTADOS
    #######################################################################################

    results = {}

    results['energiaAnual'] = EnergiaAnual
    results['energiaAnualRef'] = EnergiaAnualRef

    results['panelesNecesariosMes'] = PanelesMes
    results['mesCriticoHSP'] = MesCritico
    results['mesCriticoDimensionado'] = MesCriticoReal
    results['ofertaSolarMensual'] = OfertaMes
    results['ratioDemandaOferta'] = Ratio

    results['numPanelesNecesarios'] = NumPanelesNecesarios
    results['numPanelesMaximos'] = NumPanelesMax
    results['numPanelesInstalados'] = NumPaneles
    results['limitadoSuperficie'] = LimitadoSuperficie

    results['potenciaNecesaria[kWp]'] = NumPanelesNecesarios*PotPico
    results['potenciaMaxima[kWp]'] = NumPanelesMax*PotPico
    results['potenciaInstalada[kWp]'] = NumPaneles*PotPico

    results['demandaHoraria[kWh]'] = DemandaHoraria.tolist()
    results['produccionFVHoraria[kWh]'] = EnergiaFVHoraria.tolist()

    results['energiaAutoconsumidaHoraria[kWh]'] = EnergiaAutoconsumida.tolist()
    results['energiaRedHoraria[kWh]'] = EnergiaRed.tolist()
    results['energiaExcedenteHoraria[kWh]'] = EnergiaExcedente.tolist()

    results['energiaDemandaAnual[kWh]'] = EnergiaDemandaAnual
    results['energiaFVAnual[kWh]'] = EnergiaFVAnual
    results['energiaAutoconsumidaAnual[kWh]'] = EnergiaAutoconsumidaAnual
    results['energiaRedAnual[kWh]'] = EnergiaRedAnual
    results['energiaExcedenteAnual[kWh]'] = EnergiaExcedenteAnual

    results['coberturaEnergetica[%]'] = CoberturaEnergetica
    results['autosuficiencia[%]'] = Autosuficiencia
    results['autoconsumo[%]'] = Autoconsumo

    results['costeSinFV[€/año]'] = CosteSinFV
    results['costeRedConFV[€/año]'] = CosteRed
    results['ahorroAutoconsumo[€/año]'] = AhorroAutoconsumo
    results['ingresoExcedentes[€/año]'] = IngresoExcedentes
    results['costeNetoConFV[€/año]'] = CosteNetoConFV
    results['beneficioEnergetico[€/año]'] = BeneficioEnergetico

    results['v'] = V
    results['i'] = I
    results['p'] = P

    results['vRef'] = V_Ref
    results['iRef'] = I_Ref
    results['pRef'] = P_Ref

    results['VAN'] = VAN
    results['PR'] = PR
    results['TIR'] = TIR_

    results['inversionTotal[M€]'] = str(round(INVTotal,2))

    results['CF[%]'] = str(round(CF,2))
    results['CFRef[%]'] = str(round(CFRef,2))

    results['emisionesEvitadasVidaUtil[MtCO2]'] = str(EmisionesEvitadasVidaUtil)
    results['emisionesEvitadasVidaUtilRef[MtCO2]'] = str(EmisionesEvitadasVidaUtilRef)

    results['vidaUtil[años]'] = str(vg.VidaUtil)

    results['emisionesEvitadasAnual[MtCO2]'] = str(EmisionesEvitadasAnual)
    results['emisionesEvitadasAnualRef[MtCO2]'] = str(EmisionesEvitadasAnualRef)

    results['LCOE[€/MWh]'] = str(round(lcoe,2))
    results['LCOERef[€/MWh]'] = str(round(lcoeRef,2))

    return results
###Saco la funcion cargar_tarifa_entsoe de la funcion makeCals para que se pueda llamar desde el metodo multicriterio una sola vez
def cargar_tarifa_entsoe(FechaInicio, Fechafinal, country_code):

    tz = "Europe/Brussels"

    ###############################################################################
    # 1. DEFINIMOS LAS FECHAS
    ###############################################################################

    start_local = pd.to_datetime(FechaInicio, format="%d/%m/%Y").tz_localize(tz)

    end_local_exclusive = pd.to_datetime(Fechafinal, format="%d/%m/%Y").tz_localize(tz) + pd.Timedelta(days=1)

    start_utc = start_local.tz_convert("UTC")
    end_utc_exclusive = end_local_exclusive.tz_convert("UTC")

    print("\n============================================")
    print("DESCARGA TARIFA ENTSO-E")
    print("============================================")
    print("País:", country_code)
    print("Fecha inicio:", start_utc)
    print("Fecha final:", end_utc_exclusive)

    ###############################################################################
    # 2. DESCARGAMOS PRECIOS DE ENTSO-E
    ###############################################################################

    TafEnergy = callentsoe(country_code, start_utc, end_utc_exclusive)

    # Comprobamos que se han descargado correctamente

    if TafEnergy is None:
        raise ValueError("ENTSO-E no ha devuelto datos. Revisar Tarifa_entsoe.py")

    if len(TafEnergy) == 0:
        raise ValueError("ENTSO-E ha devuelto una serie vacía")

    print("Número de precios descargados:", len(TafEnergy))
    print("Primeros precios:")
    print(TafEnergy.head())

    ###############################################################################
    # 3. CONVERTIMOS LOS PRECIOS A UTC
    ###############################################################################

    if TafEnergy.index.tz is None:

        TafEnergy.index = TafEnergy.index.tz_localize("UTC")

    else:

        TafEnergy = TafEnergy.tz_convert("UTC")

    TafEnergy = TafEnergy.sort_index()

    # Eliminamos posibles duplicados

    TafEnergy = TafEnergy.groupby(TafEnergy.index).mean()

    ###############################################################################
    # 4. CONVERTIMOS LOS PRECIOS A VALORES HORARIOS
    ###############################################################################

    # Esto permite trabajar tanto con precios horarios como de 15 minutos

    TafEnergy = TafEnergy.resample("h").mean()

    ###############################################################################
    # 5. CONSTRUIMOS EL VECTOR HORARIO COMPLETO
    ###############################################################################

    full_utc = pd.date_range(
        start=start_utc,
        end=end_utc_exclusive,
        freq="h",
        inclusive="left"
    )

    TafEnergy = TafEnergy.reindex(full_utc)

    # Comprobamos que no falten precios

    PreciosFaltantes = TafEnergy.isna().sum()

    print("Precios horarios esperados:", len(full_utc))
    print("Precios horarios faltantes:", PreciosFaltantes)

    if PreciosFaltantes > 0:
        raise ValueError("Faltan precios horarios de ENTSO-E: " + str(PreciosFaltantes))

    ###############################################################################
    # 6. CONVERTIMOS A HORA LOCAL
    ###############################################################################

    TafEnergy = TafEnergy.tz_convert(tz)

    ###############################################################################
    # 7. CONVERTIMOS DE €/MWh A €/kWh
    ###############################################################################

    TafEnergy = TafEnergy/1000

    ###############################################################################
    # 8. COMPROBAMOS LOS RESULTADOS
    ###############################################################################

    print("\nRESULTADOS TARIFA ENTSO-E")
    print("Número de horas:", len(TafEnergy))
    print("Precio medio [€/kWh]:", round(TafEnergy.mean(), 5))
    print("Precio mínimo [€/kWh]:", round(TafEnergy.min(), 5))
    print("Precio máximo [€/kWh]:", round(TafEnergy.max(), 5))

    TafEnergy.to_csv("Tafprueba.csv", header=True)

    return TafEnergy


###############################################################################
# KEY PERFORMANCE INDICATOR
###############################################################################
# EMISIONES

# LCOE
# CAPACITY FACTOR
################################################################################
# EXPORTAR RESULTADOS
##############################################################################



'''def varitaionCoord(coordX, coordY):

        with open('static/datos/provincias.geojson', 'r') as archivo_json:
            # Carga el contenido del archivo JSON en una estructura de datos de Python
            data = json.load(archivo_json)

        features = data['features']

        # Punto de ejemplo (longitud, latitud)
        punto_embalse = Point(coordX, coordY)

        # Verificar la pertenencia del punto a las provincias
        for feature in features:
            geometry = shape(feature["geometry"])
            if geometry.contains(punto_embalse):
                if geometry.contains(punto_embalse):
                    return feature["properties"]["Variacion"]
        return -10'''

def varitaion(denominacion):

        nameFileDistances = "static/datos/distanciasVariaciones.csv"
        fileDistance = pd.read_csv(nameFileDistances, delimiter=';', index_col=False)
        nombre = fileDistance['nombre']
        variacion = fileDistance['variacion']

        for i in range(0, nombre.size):
            if nombre[i] == denominacion:
                return variacion[i]
        return 0


'''
    Funcion para calcular la producción energetica para una masa de agua
'''
def cal_Produccion(dataGIS, tafEnergy=None):
        t0=time.time()

        '''dataGIS={'fechaInicio': '06/10/2026', 'fechaFin': '21/10/2026', 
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
                                            {'area': 73600, 'cultivo': 'PATATA', 'diferencia_cota': -13, 'distancia': 1050.0482727492818, 'presion': 6}]
                    }'''

        #ModeloSolar='Modelo_Diodo_Simple' # 'Modelo_energetico' #Tiene que venir del GIS Podemos comparar a ver si aporta algo el Diodo simple con MPPT
        ModeloSolar = dataGIS['modeloSeleccionado']#'Modelo_energetico'

        #BotonCalculo='UserDefined' #'Dimensionado' Si es Dimensionado calcula el maximo numero de paneles, sino calculo la energia con los paneles que se metan
        if dataGIS['numPaneles'] == -1:
            BotonCalculo = 'Dimensionado'
        else:
            BotonCalculo = 'UserDefined'

        '''if BotonCalculo=='Dimensionado': #OJO cuando se llame a la función de multicriterio o de dimensionado NumPaneles debe ser -1
            dataGIS['numPaneles']=-1
        else:
            dataGIS['numPaneles'] = dataGIS['numPaneles']'''

        resultsEmbalse= makeCalcs(dataGIS, ModeloSolar, BotonCalculo, tafEnergy)
        t1=time.time()
        resultsEmbalse["fechaInicio"]=dataGIS['fechaInicio']
        resultsEmbalse["fechaFin"]=dataGIS['fechaFin']
        #print("resultados Embalse: ", resultsEmbalse)
        print('El tiempo que tarda en correr es [min]: ', round((t1-t0)/60,2))
        return resultsEmbalse


def makeCalcs_multicriterio(data, ModeloSolar, datoSolar):
    ###############################################################################
    #  PASO 1: Extraer todos los datos que vienen del gis en un diccioanrio
    ###############################################################################

    Latitud = data['latitud']  # [º]
    Longitud = data['longitud']  # [º]
    SupFVMax = float(data['area'])  # [m2]

    LongitudPanel = float(data['panel']['Long Side'])  # [m]
    AnchoPanel = float(data['panel']['Short Side'])  # [m]
    #    EspesorPanel = float(panel["Espesor"])     # [m]
    PotPico = float(data['panel']['Pmax']) / 1000  # [kW]

    # print(PotPico)

    SupPaneles = LongitudPanel * AnchoPanel

    Inclinacion = float(data['inclinacion'])
    Orientacion = float(data['orientacion'])

    FechaInicio = data['fechaInicio']
    Fechafinal = data['fechaFin']

    TONC = float(data['panel']['NOCT'])

    NumPaneles = float(data['numPaneles'])

    HoraDelAnio = int(data['horaDelAnio'])
    #######################################################################################
    # PASO 2. OBTENEMOS EL NUMERO DE PANELES
    #####################################################################################
    #   Si  quiere que se le calcule numPaneles debería ser -1
    if NumPaneles == -1:
        NumPaneles = NumMaxPaneles(Latitud, Inclinacion, LongitudPanel, AnchoPanel, SupFVMax)
    else:
        NumPanelesMax = NumMaxPaneles(Latitud, Inclinacion, LongitudPanel, AnchoPanel, SupFVMax)
        if NumPaneles <= NumPanelesMax:
            NumPaneles = NumPaneles
        else:
            NumPaneles = NumPanelesMax
            print('El numero de paneles introducido supera al máximo permitido')

    ####################################################################################
    # PASO 4. CORREGIMOS IRRADIANCIA
    #######################################################################################

    BIPV = (data['panel']['BIPV'])
    Irradiancia = Inclinationcorrection(datoSolar, Inclinacion, Orientacion, Latitud, Longitud, FechaInicio, Fechafinal,
                                        BIPV)

    ####################################################################################
    # PASO 5. CALCULO DE PRODUCCION
    ###################################################################################

    # Calculo de la temperatura con sistema de refrigeracion

    TemperaturaRef = rf.Refrigeracion(Irradiancia)
    Temperatura = rf.SinRefrigeracion(Irradiancia, TONC)

    #    print(TemperaturaRef)
    if ModeloSolar == 'Modelo_Diodo_Simple':
        # Dentro de la funcion calcProduccionAnual hay que llamar a los datos de los paneles del SIG
        EnergiaAnual = calcProduccionAnual(Temperatura, Irradiancia, NumPaneles, data)
        EnergiaAnualRef = calcProduccionAnual(TemperaturaRef, Irradiancia, NumPaneles, data)
    elif ModeloSolar == 'Modelo_energetico':
        EnergiaAnual = calcProduccionAnualSimplified(Temperatura, Irradiancia, NumPaneles, data)
        EnergiaAnualRef = calcProduccionAnualSimplified(TemperaturaRef, Irradiancia, NumPaneles, data)

    # print ("EnergiaAnualRef",EnergiaAnualRef.shape[0])

    results = {}
    results['energiaAnual'] = EnergiaAnual
    results['energiaAnualRef'] = EnergiaAnualRef


    # CAPACITY FACTOR [Escalar]
    CFRef = kpi.CapacityFactor(NumPaneles, sum(EnergiaAnualRef) * 10 ** -3, PotPico)
    results['CFRef[%]'] = str(round(CFRef, 2))


    # EMISIONES EmisionesEvitadasAnual [8760 valores] y EmisionesEvitadasVidaUtil [Escalar]
    EmisionesEvitadasAnual, EmisionesEvitadasVidaUtil = kpi.Emisiones(sum(EnergiaAnual))
    results['emisionesEvitadasAnual[MtCO2]'] = str(round(EmisionesEvitadasAnual, 2))

    # LCOE [Escalar]
    lcoeRef = kpi.LCOE(sum(EnergiaAnualRef) * 10 ** -3, NumPaneles, PotPico, vg.PrecioWp_Flotante, vg.CosteOM_Flotante)
    results['LCOERef[€/MWh]'] = str(round(lcoeRef, 2))

    return results



'''
    Función para calcular la producción de energía para el algoritmo multicriterio.
'''
def cal_Produccion_multicriterio(dataGIS, datoSolar):
    '''Data Gis:  {'fechaInicio': '01/01/2025', 'fechaFin': '31/12/2025',
                    'numPaneles': -1, 'orientacion': '0', 'inclinacion': '23',
                    'panel': {'A_c': '0.662', 'BIPV': 'Y', 'ISC_Rear': '1.53',
                            'Ipmax': '10.5', 'Isc': '10.88', 'Long Side': '2.172',
                            'Manufacturer': 'LG Electronics Inc.', 'Model Number': 'Bi_LG425N2T-E6',
                            'NOCT': '42', 'N_p': '1', 'N_s': '144', 'PTC': '425', 'Pmax': '425',
                            'Prear_max': '60', 'Short Side': '1.12', 'Tc_isc': '0.04', 'Tc_pmax':
                            '-0.33', 'Tc_voc': '-0.26', 'Technology': 'Mono-c-Si', 'Voc': '48.8', 'Vpmax': '48'},
                     'area': np.float64(17791.846),
                     'modeloSeleccionado': 'Modelo_energetico', 'horaDelAnio': 10,
                     'longitud': -5.080377774716664, 'latitud': 41.05588080605435}
            Dato Solar:   llamada a pvgis con los datos de radiación solar   (temp_air  relative_humidity  ghi  dni  dhi   IR(h)  wind_speed  wind_direction  pressure)
    '''
    # ModeloSolar='Modelo_Diodo_Simple' # 'Modelo_energetico' #Tiene que venir del GIS Podemos comparar a ver si aporta algo el Diodo simple con MPPT
    ModeloSolar = dataGIS['modeloSeleccionado']  # 'Modelo_energetico'
    resultsEmbalse = makeCalcs_multicriterio(dataGIS, ModeloSolar, datoSolar)
    resultsEmbalse["fechaInicio"] = dataGIS['fechaInicio']
    resultsEmbalse["fechaFin"] = dataGIS['fechaFin']
    # print("resultados Embalse: ", resultsEmbalse)

    return resultsEmbalse