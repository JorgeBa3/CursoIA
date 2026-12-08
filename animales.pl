% Hechos
masgrande(ballena, leon).
masgrande(leon, cuervo).
masgrande(cuervo, luciernaga).

% Regla

% Caso base
mucho_mas_grande(A, B) :- 
    masgrande(A, B).

% Caso recursivo
mucho_mas_grande(A, B) :- 
    masgrande(A, C),
    mucho_mas_grande(C, B).
