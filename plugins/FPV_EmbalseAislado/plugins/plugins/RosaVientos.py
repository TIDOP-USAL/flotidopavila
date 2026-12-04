import pandas as pd
import ast
import math as mt

def VectorVientoPredominante():
    Ruta='../DataBase/rosa_vientos_frecuencia.csv'
    TodasRosas = pd.read_csv(Ruta, sep=';')


    V_NS=[]
    V_EO=[]
    for j in range(0,len(TodasRosas['rosa'])):
        Rosa = ast.literal_eval(TodasRosas['rosa'][j])
        x=0
        y=0
        for i in range (0, len(Rosa['rose'])):
            x=x+Rosa['rose'][i]['value']*mt.cos(mt.radians(90-Rosa['rose'][i]['center_degrees']))
            y = y + Rosa['rose'][i]['value'] * mt.sin(mt.radians(90-Rosa['rose'][i]['center_degrees']))

        Magnitud=mt.sqrt(x**2+y**2)
        Argumento=mt.atan2(y,x)

        V_NS.append(Magnitud*mt.cos(Argumento)) #es lo mismo que x
        V_EO.append(Magnitud*mt.sin(Argumento)) #es lo mismo que y

    print('x', x)
    print('y', y)
    print('Magnitud', Magnitud )
    print('Argumento',90-mt.degrees(Argumento)) #El 90 es porque math trabaja con el 0 en el este y nosotros lo tenemos en el norte, estaríamos sacando el complementario

    #print('N-S',V_NS)
    #print('E-O', V_EO)

    return V_NS

if __name__ == "__main__":
    V_NS=VectorVientoPredominante()
    df = pd.DataFrame(V_NS, columns=['Valores'])
    df.to_excel('V_NS.xlsx', index=False)


    print(V_NS)