###############################################################################
#  Calculo_Regadio.py
#
# Cálculo de necesidades de agua y demanda energética de regadíos asociados
# a una masa de agua.
#
##############################################################################

import plugins.FPV_EmbalseAislado.DemandaRegadio as dr
import plugins.FPV_EmbalseAislado.produccion as pr

def Calculo(dataGIS,ModeloSolar, BotonCalculo, tafEnergy):

    cultivos = pr.obtener_cultivos(dataGIS["regadiosSeleccionados"])
    print("Cultivos de agua: ", cultivos)
    
    '''cultivos = { #Datos inventados
    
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
        }'''
       


    Demanda=dr.main(dataGIS,cultivos)
    Produccion=pr.makeCalcs(dataGIS, ModeloSolar, BotonCalculo, tafEnergy, Demanda, cultivos)
    
    Resultados={'Demanda':Demanda,
                'Produccion': Produccion}       
      
    
    return Resultados

def cal_Produccion_Regadio(dataGIS, tafEnergy=None):
    
    '''dataGIS={'fechaInicio': '01/01/2025', 'fechaFin': '31/12/2025',
            'numPaneles': -1, 'orientacion': '0', 'inclinacion': '23',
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
    '''

    ModeloSolar = dataGIS['modeloSeleccionado']#'Modelo_energetico'

    #BotonCalculo='UserDefined' #'Dimensionado' Si es Dimensionado calcula el maximo numero de paneles, sino calculo la energia con los paneles que se metan
    if dataGIS['numPaneles'] == -1:
        BotonCalculo = 'Dimensionado'
    else:
        BotonCalculo = 'UserDefined'
    
    tafEnergy = [65.29/1000] * 8760
        
    Resultados= Calculo(dataGIS,ModeloSolar, BotonCalculo, tafEnergy)
    
    ###############################################################################
    # GPT
    ###############################################################################  

    Demanda = Resultados["Demanda"]
    Produccion = Resultados["Produccion"]
    Produccion["fechaInicio"] = dataGIS['fechaInicio']
    Produccion["fechaFin"] = dataGIS['fechaFin']

    Meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
             "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]


    ###############################################################################
    # 1. DATOS GENERALES
    ###############################################################################

    '''print("\n")
    print("============================================================")
    print("                 DATOS GENERALES")
    print("============================================================")

    print("Fecha inicio:", dataGIS["fechaInicio"])
    print("Fecha final:", dataGIS["fechaFin"])
    print("Modelo solar:", ModeloSolar)
    print("Superficie de la masa de agua [m2]:", round(dataGIS["area"],2))
    print("Número de parcelas de regadío:", Demanda["numero_plantaciones"])
    print("Superficie total de regadío [ha]:", round(Demanda["superficie_total"]/10000,2))


    ###############################################################################
    # 2. DEMANDA HÍDRICA Y ENERGÉTICA
    ###############################################################################

    print("\n")
    print("============================================================")
    print("              DEMANDA TOTAL DE REGADÍO")
    print("============================================================")

    print("Volumen neto anual [m3]:", round(Demanda["volumen_neto_anual"],2))
    print("Volumen bruto anual [m3]:", round(Demanda["volumen_bruto_anual"],2))
    print("Demanda eléctrica anual [kWh]:", round(Demanda["energia_anual"],2))
    print("Demanda eléctrica anual [MWh]:", round(Demanda["energia_anual"]/1000,2))


    ###############################################################################
    # 3. DEMANDA POR PARCELA
    ###############################################################################

    print("\n")
    print("============================================================")
    print("                 DEMANDA POR PARCELA")
    print("============================================================")

    for i in range(0,len(Demanda["detalle_regadio"])):

        regadio = Demanda["detalle_regadio"][i]

        print("\nParcela:", i+1)
        print("Cultivo:", regadio["cultivo"])
        print("Superficie [ha]:", round(regadio["area"]/10000,2))
        print("Necesidad de riego [mm/año]:", round(regadio["necesidad_riego_anual"],2))
        print("Volumen bruto anual [m3]:", round(regadio["volumen_bruto_anual"],2))
        print("Altura manométrica [mca]:", round(regadio["altura_manometrica"],2))
        print("Demanda eléctrica anual [kWh]:", round(regadio["energia_anual"],2))


    ###############################################################################
    # 4. DIMENSIONADO DE LA INSTALACIÓN FPV
    ###############################################################################

    print("\n")
    print("============================================================")
    print("                DIMENSIONADO FPV")
    print("============================================================")

    print("Mes crítico:", Meses[Produccion["mesCriticoDimensionado"]])
    print("Paneles necesarios:", Produccion["numPanelesNecesarios"])
    print("Paneles máximos por superficie:", Produccion["numPanelesMaximos"])
    print("Paneles instalados:", Produccion["numPanelesInstalados"])
    print("Limitado por superficie:", Produccion["limitadoSuperficie"])

    print("Potencia necesaria [kWp]:", round(Produccion["potenciaNecesaria[kWp]"],2))
    print("Potencia máxima [kWp]:", round(Produccion["potenciaMaxima[kWp]"],2))
    print("Potencia instalada [kWp]:", round(Produccion["potenciaInstalada[kWp]"],2))


    ###############################################################################
    # 5. DIMENSIONADO MENSUAL
    ###############################################################################

    print("\n")
    print("============================================================")
    print("                 DIMENSIONADO MENSUAL")
    print("============================================================")

    print("Mes             Demanda [kWh]     Paneles necesarios")

    for i in range(0,12):

        print(Meses[i].ljust(16),
              str(round(Demanda["energia_mensual"][i],2)).rjust(12),
              str(Produccion["panelesNecesariosMes"][i]).rjust(18))


    ###############################################################################
    # 6. PRODUCCIÓN Y BALANCE ENERGÉTICO
    ###############################################################################

    print("\n")
    print("============================================================")
    print("                BALANCE ENERGÉTICO ANUAL")
    print("============================================================")

    print("Demanda eléctrica [kWh]:", round(Produccion["energiaDemandaAnual[kWh]"],2))
    print("Producción FV [kWh]:", round(Produccion["energiaFVAnual[kWh]"],2))
    print("Energía autoconsumida [kWh]:", round(Produccion["energiaAutoconsumidaAnual[kWh]"],2))
    print("Energía comprada a red [kWh]:", round(Produccion["energiaRedAnual[kWh]"],2))
    print("Excedentes FV [kWh]:", round(Produccion["energiaExcedenteAnual[kWh]"],2))

    print("\nCobertura energética anual [%]:", round(Produccion["coberturaEnergetica[%]"],2))
    print("Autosuficiencia [%]:", round(Produccion["autosuficiencia[%]"],2))
    print("Autoconsumo FV [%]:", round(Produccion["autoconsumo[%]"],2))


    ###############################################################################
    # 7. ANÁLISIS ECONÓMICO
    ###############################################################################

    print("\n")
    print("============================================================")
    print("                  ANÁLISIS ECONÓMICO")
    print("============================================================")

    print("Inversión inicial [€]:", Produccion["inversionTotal[M€]"])
    print("Coste eléctrico sin FV [€/año]:", round(Produccion["costeSinFV[€/año]"],2))
    print("Coste eléctrico de red con FV [€/año]:", round(Produccion["costeRedConFV[€/año]"],2))
    print("Ahorro por autoconsumo [€/año]:", round(Produccion["ahorroAutoconsumo[€/año]"],2))
    print("Ingresos por excedentes [€/año]:", round(Produccion["ingresoExcedentes[€/año]"],2))
    print("Coste eléctrico neto con FV [€/año]:", round(Produccion["costeNetoConFV[€/año]"],2))
    print("Beneficio energético anual [€/año]:", round(Produccion["beneficioEnergetico[€/año]"],2))

    print("\nVAN final [€]:", round(Produccion["VAN"][-1],2))
    print("TIR [%]:", Produccion["TIR"])
    print("Periodo de retorno [años]:", round(Produccion["PR"],2))
    print("Vida útil [años]:", Produccion["vidaUtil[años]"])

    print("LCOE terrestre [€/MWh]:", Produccion["LCOE[€/MWh]"])
    print("LCOE flotante [€/MWh]:", Produccion["LCOERef[€/MWh]"])


    ###############################################################################
    # 8. INDICADORES ADICIONALES
    ###############################################################################

    print("\n")
    print("============================================================")
    print("                INDICADORES ADICIONALES")
    print("============================================================")

    print("Factor de capacidad terrestre [%]:", Produccion["CF[%]"])
    print("Factor de capacidad flotante [%]:", Produccion["CFRef[%]"])

    print("Emisiones evitadas FPV anuales [tCO2]:", round(float(Produccion["emisionesEvitadasAnualRef[MtCO2]"])*10**6,8))
    print("Emisiones evitadas FPV vida útil [tCO2]:", round(float(Produccion["emisionesEvitadasVidaUtilRef[MtCO2]"])*10**6,8))'''
    return Produccion, Demanda
 


 
    
