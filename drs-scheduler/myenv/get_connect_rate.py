import pandas as pd
import numpy as np
from sklearn.neighbors import KNeighborsRegressor


class GetConnectRate:
    def __init__(self):
        data = pd.read_csv('data.csv')
        X = data[['node_num', 'lose_rate']].to_numpy(dtype=np.float32)
        for i in range(len(X)):
            X[i] = [(X[i][0] - 5) / 15, X[i][1]]
        Y = data['lose_rate'].to_numpy()
        X_train, y_train = X, Y
        self.model = KNeighborsRegressor()
        self.model.fit(X_train, y_train)

    def get_rate(self, X):
        for i in range(len(X)):
            X[i] = [(X[i][0] - 5) / 15, X[i][1]]
        y = self.model.predict(X)
        return y

if __name__ == '__main__':
    m = GetConnectRate()
    X = [[10, 0.5]]
    print(m.get_rate(X))