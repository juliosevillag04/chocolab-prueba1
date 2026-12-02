"""Ejecutar con python -m unittest discover -s tests -p "av_*.py"."""
import unittest
from unittest.mock import patch
import subprocess

from app import app
from av_nucleo import EntradaInvalida, parse, x, y, z
from av_resolver import resolver


def solve(operation, **fields):
    return resolver({'operation':operation,**fields})


def answer(result, label):
    return next(item['value']['text'] for item in result['answers'] if item['label']==label)


def verified(result):
    return any('La diferencia es cero.' in item['text'] for item in result['checks'])


class Entrada(unittest.TestCase):
    def test_mathlive_y_texto(self):
        expr = parse(r'\frac{3}{2}xy+\sqrt{z^{2}}+\sin\left(z\right)',(x,y,z))
        self.assertEqual(str(expr.value),'3*x*y/2 + sin(z) + Abs(z)')
        self.assertEqual(str(parse('1e-2+2,5').value),'251/100')

    def test_no_acepta_variables_ajenas(self):
        for entry in ('foo(x)','z+1','sin(1','x==4','1/0','x^100'):
            with self.subTest(entry=entry), self.assertRaises(EntradaInvalida):
                parse(entry,(x,y))

    def test_division_cancelada_preserva_dominio(self):
        expr = parse('(x-y)/(x-y)',(x,y))
        self.assertEqual(expr.value,1)
        with self.assertRaises(EntradaInvalida):
            expr.at({x:1,y:1})


class AlgebraVectorial(unittest.TestCase):
    def test_angulo_y_norma(self):
        r=solve('vectores',dim='xy',Ax='3',Ay='4',Bx='-4',By='3',k='2')
        self.assertEqual(answer(r,'Ángulo entre A y B (grados)'),'90')
        self.assertEqual(answer(r,'‖A‖'),'5')

    def test_proyeccion_y_trabajo_negativo(self):
        r=solve('proyeccion',dim='xy',Ax='3',Ay='4',Bx='-2',By='0')
        self.assertEqual(answer(r,'Proyección vectorial de A sobre B'),'(3, 0)')
        self.assertEqual(answer(r,'Componente escalar de A sobre B'),'-3')
        self.assertEqual(answer(r,'Trabajo de A como fuerza y B como desplazamiento'),'-6')

    def test_proyeccion_cero(self):
        with self.assertRaises(EntradaInvalida):
            solve('proyeccion',dim='xy',Ax='1',Ay='2',Bx='0',By='0')

    def test_area_y_volumen_por_producto_mixto(self):
        r=solve('cruz',Ax='1',Ay='0',Az='0',Bx='0',By='2',Bz='0',Cx='0',Cy='0',Cz='-3')
        self.assertEqual(answer(r,'Producto mixto con signo'),'-6')
        self.assertEqual(answer(r,'Volumen del paralelepípedo'),'6')

    def test_recta_director_con_dos_ceros(self):
        r=solve('recta',mode='direction',Px='0',Py='4',Pz='5',Bx='1',By='0',Bz='0')
        self.assertEqual(sum(a['label'].startswith('Coordenada fija') for a in r['answers']),2)

    def test_rectas_alabeadas(self):
        r=solve('posicion',mode='lines',Px='0',Py='0',Pz='0',Qx='0',Qy='0',Qz='1',
                Ax='1',Ay='0',Az='0',Bx='0',By='1',Bz='0')
        self.assertIn('alabeadas',answer(r,'Relación'))

    def test_plano_colineal(self):
        with self.assertRaises(EntradaInvalida):
            solve('plano',mode='points',Px='0',Py='0',Pz='0',Bx='1',By='1',Bz='1',Cx='2',Cy='2',Cz='2')


class CurvasYDerivadas(unittest.TestCase):
    def test_limite_vectorial_en_un_hueco(self):
        r=solve('vector_limite',dim='xy',Rx='sin(t)/t',Ry='t^2',at='0')
        self.assertEqual(answer(r,'Límite bilateral'),'(1, 0)')
        self.assertIn('no está definida',answer(r,'Continuidad en t₀'))

    def test_no_hay_limite_en_dominio_aislado(self):
        r=solve('vector_limite',dim='xy',Rx='sqrt(t)',Ry='sqrt(-t)',at='0')
        self.assertEqual(answer(r,'Dominio de R'),'{0}')
        self.assertIn('No se obtuvo',answer(r,'Límite vectorial'))

    def test_no_evalua_derivada_en_esquina(self):
        r=solve('vector_derivada',dim='xy',Rx='abs(t)',Ry='t',order='1',at='0')
        self.assertIn('No existe',answer(r,'Derivada solicitada en t₀'))

    def test_integral_vectorial(self):
        r=solve('vector_integral',dim='xy',mode='defined',Rx='t^2',Ry='cos(t)',ta='0',tb='pi')
        self.assertEqual(answer(r,'Integral vectorial'),'(pi**3/3, 0)')

    def test_helice(self):
        r=solve('arco',dim='xyz',Rx='cos(t)',Ry='sin(t)',Rz='t',ta='0',tb='2*pi',at='0')
        self.assertEqual(answer(r,'Longitud de arco'),'2*sqrt(2)*pi')
        self.assertEqual(answer(r,'Curvatura en t₀'),'1/2')
        self.assertEqual(answer(r,'Normal principal en t₀'),'(-1, 0, 0)')

    def test_trayectorias_distintas(self):
        r=solve('mult_limite',dim='xy',mode='limit',path='default',f='x*y/(x^2+y^2)',Px='0',Py='0')
        self.assertEqual(answer(r,'Límite'),'No existe')

    def test_cota_uniforme(self):
        r=solve('mult_limite',dim='xy',mode='limit',path='default',f='x^2*y/(x^2+y^2)',Px='0',Py='0')
        self.assertEqual(answer(r,'Límite'),'0')
        self.assertTrue(any(q['title']=='Cota uniforme' for q in r['checks']))

    def test_dominio_cuatro_variables(self):
        r=solve('mult_limite',dim='xyzw',mode='domain',f='sqrt(1-x^2-y^2-z^2-w^2)')
        self.assertIn('w**2',answer(r,'Condición de dominio'))

    def test_parcial_mixta_orden_tres(self):
        r=solve('parciales',dim='xyz',f='x^3*y*z',order='3',derivative1='x',derivative2='z',derivative3='x')
        self.assertEqual(answer(r,'Parcial en el orden x, z, x'),'6*x*y')

    def test_gradiente_y_direccion(self):
        r=solve('direccional',dim='xy',f='x^2+2*y^2',Px='1',Py='1',Dx='3',Dy='4')
        self.assertEqual(answer(r,'Derivada direccional en P'),'22/5')

    def test_punto_fuera_de_nivel(self):
        with self.assertRaises(EntradaInvalida):
            solve('tangente',mode='implicit',f='x^2+y^2+z^2=1',Px='1',Py='1',Pz='0')

    def test_lagrange_en_circulo(self):
        r=solve('lagrange',dim='xy',count='one',f='x+2*y',g1='x^2+y^2=1')
        self.assertEqual(answer(r,'Mínimo absoluto en la restricción'),'-sqrt(5)')
        self.assertEqual(answer(r,'Máximo absoluto en la restricción'),'sqrt(5)')


class Integrales(unittest.TestCase):
    def test_area_polar(self):
        r=solve('multiple',system='polar',quantity='area',Ia='0',Ib='2',Ja='0',Jb='2*pi')
        self.assertEqual(answer(r,'Área'),'4*pi')

    def test_volumen_tetraedro(self):
        r=solve('multiple',system='zyx',quantity='volume',Ia='0',Ib='1-y-z',Ja='0',Jb='1-z',Ka='0',Kb='1')
        self.assertEqual(answer(r,'Volumen'),'1/6')
        self.assertEqual(len(r['plot']['traces']),6)

    def test_integral_no_elemental_devuelve_estimacion(self):
        r=solve('multiple',system='xy',quantity='integral',f='cos(y^2)',Ia='0',Ib='1',Ja='0',Jb='1')
        self.assertAlmostEqual(float(r['table']['rows'][1][1]['text']),0.904524238,places=7)

    def test_limites_invertidos_en_parte_de_region(self):
        with self.assertRaises(EntradaInvalida):
            solve('multiple',system='xy',quantity='area',Ia='0',Ib='1-2*x',Ja='0',Jb='1')

    def test_integrando_con_polo_interior(self):
        with self.assertRaises(EntradaInvalida):
            solve('multiple',system='xy',quantity='integral',f='1/(y-1/3)',Ia='0',Ib='1',Ja='0',Jb='1')

    def test_polo_de_orden_par_fuera_de_la_malla(self):
        with self.assertRaises(EntradaInvalida):
            solve('multiple',system='xy',quantity='integral',f='1/(y-1/7)^2',Ia='0',Ib='1',Ja='0',Jb='1')

    def test_integral_impropia_convergente_en_frontera(self):
        result=solve('multiple',system='xy',quantity='integral',f='1/sqrt(y)',Ia='0',Ib='1',Ja='0',Jb='1')
        self.assertEqual(answer(result,'Valor de la integral'),'2')

    def test_camino_cerrado_en_dominio_perforado(self):
        r=solve('campo',dim='xy',evaluation='symbolic',Fx='-y/(x^2+y^2)',Fy='x/(x^2+y^2)')
        self.assertEqual(answer(r,'Rotacional escalar (componente z)'),'0')
        self.assertIn('no es conservativo',answer(r,'Conservatividad'))

    def test_gravedad(self):
        r=solve('gravedad',k='12',Ax='3',Ay='0',Az='0',Bx='0',By='2',Bz='0')
        self.assertEqual(answer(r,'Trabajo de A a B'),'2')

    def test_linea_por_tres_segmentos(self):
        r=solve('linea',dim='xy',mode='work',path='polygon',Fx='-y',Fy='x',count='3',closed='closed',
                V1x='0',V1y='0',V2x='1',V2y='0',V3x='0',V3y='1')
        self.assertEqual(answer(r,'Trabajo o circulación'),'1')
        self.assertEqual(len(r['table']['rows']),3)

    def test_linea_orientacion_escalar(self):
        r=solve('linea',mode='scalar',path='parametric',dim='xy',f='1',Rx='cos(t)',Ry='sin(t)',ta='2*pi',tb='0')
        self.assertEqual(answer(r,'Integral con ds'),'2*pi')

    def test_green_flujo_y_circulacion(self):
        for mode,field,label in [
            ('work',{'Fx':'-y','Fy':'x'},'Circulación por Green'),
            ('flux',{'Fx':'x','Fy':'y'},'Flujo por Green')
        ]:
            for orientation,value in [('positive','2/3'),('negative','-2/3')]:
                with self.subTest(mode=mode,orientation=orientation):
                    r=solve('green',mode=mode,system='xy',sense=orientation,Ia='0',Ib='x^2',Ja='0',Jb='1',**field)
                    self.assertEqual(answer(r,label),value)
                    self.assertTrue(verified(r))

    def test_superficie_flujo_invertido(self):
        r=solve('superficie',mode='flux',surface='graph',sense='negative',h='x+y',
                Fx='0',Fy='0',Fz='1',ua='0',ub='1',va='0',vb='1')
        self.assertEqual(answer(r,'Integral de superficie'),'-1')

    def test_stokes_en_disco(self):
        r=solve('stokes',surface='parametric',sense='positive',Sx='u*cos(v)',Sy='u*sin(v)',Sz='0',
                Fx='-y/2',Fy='x/2',Fz='0',ua='0',ub='2',va='0',vb='2*pi')
        self.assertEqual(answer(r,'Circulación por Stokes'),'4*pi')
        self.assertTrue(verified(r))

    def test_gauss_solido_y_esfera(self):
        for options,value in [
            ({'solid':'bounds','Ia':'0','Ib':'1-y-z','Ja':'0','Jb':'1-z','Ka':'0','Kb':'1'},'1/2'),
            ({'solid':'sphere','Px':'1','Py':'2','Pz':'3','radius':'2'},'32*pi')
        ]:
            with self.subTest(solid=options['solid']):
                r=solve('gauss',Fx='x',Fy='y',Fz='z',**options)
                self.assertEqual(answer(r,'Flujo exterior por Gauss'),value)
                self.assertTrue(verified(r))


class IntegracionHTTP(unittest.TestCase):
    def test_pantalla_recursos_y_calculo(self):
        client=app.test_client()
        landing=client.get('/')
        self.assertEqual(landing.status_code,200)
        page=landing.get_data(as_text=True)
        self.assertLess(page.index('data-view="edo-catalogo"'),page.index('data-view="av-catalogo"'))
        with client.get('/static/js/av_interfaz.js') as resource:
            self.assertEqual(resource.status_code,200)
        res=client.post('/api/av/calcular',json={'operation':'direccional','dim':'xy','f':r'\frac{x^2}{2}+y',
                                                   'Px':'2','Py':'1','Dx':'1','Dy':'0'})
        self.assertEqual(res.status_code,200)
        self.assertEqual(answer(res.json,'Derivada direccional en P'),'2')

    def test_datos_invalidos_y_tiempo_maximo(self):
        client=app.test_client()
        self.assertEqual(client.post('/api/av/calcular',json=['mal']).status_code,400)
        self.assertEqual(client.post('/api/av/calcular',json={'operation':'falso'}).status_code,400)
        with patch('av_api.subprocess.run',side_effect=subprocess.TimeoutExpired('av',24)):
            self.assertEqual(client.post('/api/av/calcular',json={'operation':'arco'}).status_code,422)
