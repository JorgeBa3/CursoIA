% hechos
% padre(enrique, luis).
% padre(maria, luis).

% padre(enrique, ricardo).
% padre(maria, ricardo).

padre(mario, gabriela).
padre(mario, victoria).
padre(mario, lisa).

padre(patricia, gabriela).
padre(patricia, victoria).
padre(patricia, lisa).

padre(ricardo, francisco).
padre(ricardo, rose).

padre(gabriela, francisco).
padre(gabriela, rose).

padre(lisa, ana).


padre(francisco, mateo).
padre(rose, mateo).
padre(mateo, luisa).

% regla 

ancestro(A, B) :- 
    padre(A, B).

ancestro(A, B) :- 
    padre(A, C),
    ancestro(C, B).

% hermano(X, Y) :-    
%    padre(Z, X),
%    padre(Z, Y).

abuelo(X, Z) :-
    padre(Y, Z) ,
    padre(X, Y) .
    

primos(X, Z) :-
    padre(A, X) ,
    padre(B, Z) ,
    hermano(A, B).